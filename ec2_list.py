#!/usr/bin/env python3
"""
EC2 Instance Listing Tool - Optimized Python/boto3 implementation
Replaces shell-based ec2ls and ec2ls1 functions with better performance
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import List, Dict, Tuple, Optional
import time
import random
import threading

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, BotoCoreError
from tabulate import tabulate
from colorama import init, Fore, Style, Back

# Initialize colorama for cross-platform color support
init(autoreset=True)


class EC2Lister:
    """Main class for listing EC2 instances across all regions"""
    
    def __init__(self, workers: int = 8, no_sort: bool = False):
        self.workers = workers
        self.no_sort = no_sort
        self.session = boto3.Session()
        self.now = datetime.now(timezone.utc)
        self.loading_active = False
        self.loading_thread = None
        
        # Funny loading messages
        self.loading_messages = [
            "🔍 Searching for instances in the cloud (literally)...",
            "☁️ Asking Jeff Bezos where your servers are...",
            "🌍 Checking every data center on Earth...",
            "💸 Calculating your AWS bill (you might want to sit down)...",
            "🔮 Consulting the AWS crystal ball...",
            "🎮 Playing hide and seek with EC2 instances...",
            "🍕 Bribing AWS regions with pizza for faster response...",
            "🦥 Waking up sleeping instances...",
            "🎯 Throwing darts at a map to find your regions...",
            "🔧 Turning it off and on again...",
            "🌐 Traveling through the interwebs at light speed...",
            "📡 Sending carrier pigeons to each availability zone...",
            "🎪 Juggling API requests like a circus performer...",
            "🏃 Racing through regions faster than Usain Bolt...",
            "🔍 Looking under the couch cushions for lost instances...",
            "☕ Brewing coffee while AWS thinks...",
            "🎲 Rolling dice to select the fastest region...",
            "🚁 Dispatching helicopters to physical servers...",
            "📞 Calling each instance to ask if they're running...",
            "🎬 Directing the greatest instance discovery movie ever...",
            "🍿 Popping popcorn while regions respond...",
            "🏗️ Building a bridge to AWS headquarters...",
            "🎨 Painting a beautiful picture of your infrastructure...",
            "🎸 Playing guitar solo while waiting for API responses...",
            "🚀 Launching rockets to AWS satellites...",
            "🐌 Moving at the speed of government bureaucracy...",
            "🎰 Hitting the jackpot in the instance lottery...",
            "🏴‍☠️ Pirating instance data from the high seas...",
            "🧙‍♂️ Casting spells to summon your instances...",
            "🎭 Performing Shakespeare while AWS responds..."
        ]
        
    def get_regions(self) -> List[str]:
        """Get all available AWS regions"""
        try:
            ec2 = self.session.client('ec2', region_name='us-east-1')
            response = ec2.describe_regions()
            return [region['RegionName'] for region in response['Regions']]
        except NoCredentialsError:
            print("Error: No AWS credentials found. Please configure AWS CLI.", file=sys.stderr)
            sys.exit(1)
        except ClientError as e:
            print(f"Error retrieving regions: {e}", file=sys.stderr)
            sys.exit(1)
            
    def fetch_instances_for_region(self, region: str) -> Tuple[str, List[Dict]]:
        """Fetch EC2 instances for a single region with retry logic"""
        max_retries = 3
        base_delay = 0.5
        
        for attempt in range(max_retries):
            try:
                ec2 = self.session.client('ec2', region_name=region)
                
                # Build the paginator for handling large result sets
                paginator = ec2.get_paginator('describe_instances')
                page_iterator = paginator.paginate(
                    Filters=[
                        {
                            'Name': 'instance-state-name',
                            'Values': ['pending', 'running', 'shutting-down', 'stopping', 'stopped']
                        }
                    ],
                    PaginationConfig={'MaxItems': 1000}
                )
                
                instances = []
                for page in page_iterator:
                    for reservation in page.get('Reservations', []):
                        instances.extend(reservation.get('Instances', []))
                
                return region, instances
                
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', '')
                
                # Handle specific errors
                if error_code == 'UnauthorizedOperation':
                    # Skip regions we don't have access to
                    return region, []
                elif error_code == 'RequestLimitExceeded':
                    # Exponential backoff for rate limiting
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        time.sleep(delay)
                        continue
                    
                # For other errors or final retry, return empty
                return region, []
            except Exception:
                # Silent fail for unexpected errors
                return region, []
                
        return region, []
    
    def calculate_uptime(self, launch_time_str: Optional[str]) -> str:
        """Calculate uptime from launch time string"""
        if not launch_time_str:
            return "-"
            
        try:
            # Parse the launch time
            launch_time = datetime.fromisoformat(launch_time_str.replace('Z', '+00:00'))
            
            # Calculate the difference
            delta = self.now - launch_time
            
            # If negative (future time?), return dash
            if delta.total_seconds() < 0:
                return "-"
            
            # Calculate days, hours, minutes
            days = delta.days
            hours = delta.seconds // 3600
            minutes = (delta.seconds % 3600) // 60
            
            return f"{days}d {hours}:{minutes:02d}"
            
        except (ValueError, AttributeError):
            return "-"
    
    def format_instance_data(self, instance: Dict) -> Dict:
        """Extract and format instance data"""
        # Get instance name from tags
        name = "-"
        for tag in instance.get('Tags', []):
            if tag.get('Key') == 'Name':
                name = tag.get('Value', '-')
                break
        
        # Full data with all fields
        data = {
            'InstanceId': instance.get('InstanceId', '-'),
            'Name': name,
            'State': instance.get('State', {}).get('Name', '-'),
            'Type': instance.get('InstanceType', '-'),
            'PublicIP': instance.get('PublicIpAddress', '-'),
            'PrivateIP': instance.get('PrivateIpAddress', '-')
        }
        
        # Add key file
        key_name = instance.get('KeyName', '')
        data['KeyFile'] = f"{key_name}.pem" if key_name else "-"
        
        # Add launch time and uptime
        launch_time = instance.get('LaunchTime')
        if launch_time:
            # Format launch time
            data['LaunchTime'] = launch_time.strftime('%Y-%m-%d %H:%M:%S')
            # Calculate uptime for running instances
            if data['State'] == 'running':
                data['Uptime'] = self.calculate_uptime(launch_time.isoformat())
            else:
                data['Uptime'] = "-"
        else:
            data['LaunchTime'] = "-"
            data['Uptime'] = "-"
        
        return data
    
    def process_and_display_instances(self, region: str, instances: List[Dict]):
        """Process and display instances for a region"""
        if not instances:
            return
            
        # Format instance data
        formatted_instances = [self.format_instance_data(inst) for inst in instances]
        
        # Sort if required
        if not self.no_sort:
            # Sort by: 1) State (running first), 2) Type, 3) Uptime (descending)
            # For uptime sorting, we need to convert to comparable format
            def get_uptime_seconds(uptime_str):
                """Convert uptime string to seconds for sorting"""
                if uptime_str == '-' or not uptime_str:
                    return -1  # Stopped instances go to end
                # Parse "235d 5:57" format
                try:
                    parts = uptime_str.split()
                    days = int(parts[0].rstrip('d'))
                    time_parts = parts[1].split(':')
                    hours = int(time_parts[0])
                    minutes = int(time_parts[1])
                    return days * 86400 + hours * 3600 + minutes * 60
                except:
                    return -1
            
            # Sort with state priority (running=0, stopped=1), then type, then uptime desc
            formatted_instances.sort(
                key=lambda x: (
                    0 if x['State'] == 'running' else 1,  # Running instances first
                    x['Type'],  # Then by instance type
                    -get_uptime_seconds(x.get('Uptime', '-'))  # Then by uptime descending
                )
            )
        
        # Print region header with color
        print(f"\n{Fore.CYAN}{Style.BRIGHT}Region: {region}{Style.RESET_ALL}")
        
        # Display with column separators and header line
        # State comes first to show the primary grouping
        headers = ['InstanceId', 'Name', 'State', 'Type', 'KeyFile', 
                  'PublicIP', 'PrivateIP', 'LaunchTime', 'Uptime']
        
        # Group instances by state and type for display with separators
        if formatted_instances:
            # Calculate proper column widths
            col_widths = {}
            for h in headers:
                col_widths[h] = self._get_col_width(h, formatted_instances)
            
            # Calculate total table width (accounting for separators)
            # Format: | col1 | col2 | ... |
            total_width = 1  # Starting pipe
            for h in headers:
                total_width += 1 + col_widths[h] + 1  # space + content + space
            total_width += len(headers) - 1  # pipes between columns
            total_width += 1  # ending pipe
            
            border = '+' + '-' * (total_width - 2) + '+'
            
            # Print top border
            print(border)
            
            # Print header with styling (but calculate raw width)
            header_parts = []
            for h in headers:
                header_parts.append(f"{h:<{col_widths[h]}}")
            header_row_raw = '| ' + ' | '.join(header_parts) + ' |'
            print(f"{Fore.YELLOW}{Style.BRIGHT}{header_row_raw}{Style.RESET_ALL}")
            
            # Print header separator
            sep_parts = []
            for h in headers:
                sep_parts.append('-' * col_widths[h])
            sep_line = '|' + '-' + '-|-'.join(sep_parts) + '-' + '|'
            print(sep_line)
            
            # Print data rows with grouping
            prev_state = None
            prev_type = None
            
            for inst in formatted_instances:
                current_state = inst['State']
                current_type = inst['Type']
                
                # Add blank line between state groups
                if prev_state is not None and prev_state != current_state:
                    print()  # Blank line between running and stopped
                    
                # Add blank line between type groups within same state
                elif prev_state == current_state and prev_type is not None and prev_type != current_type:
                    print()  # Blank line between different instance types
                
                # Format the row with colors based on state
                row_data = []
                for h in headers:
                    value = str(inst.get(h, '-'))
                    row_data.append(value)
                
                # Color based on state
                if current_state == 'running':
                    # Running instances in green
                    state_color = Fore.GREEN
                    row_style = Fore.WHITE
                elif current_state == 'stopped':
                    # Stopped instances in dim/gray
                    state_color = Fore.RED
                    row_style = Style.DIM
                else:
                    # Other states in yellow
                    state_color = Fore.YELLOW
                    row_style = Fore.WHITE
                
                # Build the row with proper padding
                row_parts = []
                for i, (h, v) in enumerate(zip(headers, row_data)):
                    # Pad value to column width
                    padded_value = v.ljust(col_widths[h])
                    
                    if h == 'State':
                        # Color the state column
                        row_parts.append(f"{state_color}{padded_value}{Style.RESET_ALL}")
                    elif h == 'Type':
                        # Color instance types based on their family/size
                        type_color = self._get_instance_type_color(v)
                        row_parts.append(f"{type_color}{padded_value}{Style.RESET_ALL}")
                    elif h == 'Uptime' and v != '-':
                        # Highlight uptime for running instances
                        row_parts.append(f"{Fore.CYAN}{padded_value}{Style.RESET_ALL}")
                    else:
                        # Regular columns
                        row_parts.append(f"{row_style}{padded_value}{Style.RESET_ALL}")
                
                print('| ' + ' | '.join(row_parts) + ' |')
                
                prev_state = current_state
                prev_type = current_type
            
            # Print bottom border
            print(border)
        else:
            print("No instances found")
    
    def _get_col_width(self, header: str, instances: List[Dict]) -> int:
        """Calculate column width for proper alignment"""
        max_width = len(header)
        for inst in instances:
            value = str(inst.get(header, '-'))
            if len(value) > max_width:
                max_width = len(value)
        return max_width
    
    def _get_instance_type_color(self, instance_type: str) -> str:
        """Get color for instance type based on family"""
        if instance_type == '-':
            return Style.DIM
        
        # Extract the instance family (e.g., 't2', 'g4dn', 'm5')
        family = instance_type.split('.')[0] if '.' in instance_type else instance_type
        
        # Color coding by instance family
        if family.startswith('t'):  # T family (burstable, general purpose)
            return Fore.YELLOW
        elif family.startswith('m') or family.startswith('a'):  # M/A family (general purpose, balanced)
            return Fore.BLUE
        elif family.startswith('c'):  # C family (compute optimized)
            return Fore.MAGENTA
        elif family.startswith('r') or family.startswith('x') or family.startswith('z'):  # Memory optimized
            return Fore.CYAN
        elif family.startswith('g') or family.startswith('p'):  # GPU instances
            return Fore.GREEN + Style.BRIGHT
        elif family.startswith('i') or family.startswith('d') or family.startswith('h'):  # Storage optimized
            return Fore.RED
        else:
            return Fore.WHITE  # Default for unknown types
    
    def _show_loading_animation(self):
        """Display a single funny loading message while fetching data"""
        spinners = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        spinner_idx = 0
        
        # Pick one random message for this entire loading session
        message = random.choice(self.loading_messages)
        
        while self.loading_active:
            # Update only the spinner, keep the same message
            display = f"{spinners[spinner_idx]} {message}"
            print(f"\r{Fore.YELLOW}{display:<100}{Style.RESET_ALL}", end='', flush=True)
            
            spinner_idx = (spinner_idx + 1) % len(spinners)
            time.sleep(0.1)
        
        # Clear the loading message
        print("\r" + " " * 100 + "\r", end='', flush=True)
    
    def _start_loading(self):
        """Start the loading animation in a separate thread"""
        self.loading_active = True
        self.loading_thread = threading.Thread(target=self._show_loading_animation, daemon=True)
        self.loading_thread.start()
    
    def _stop_loading(self):
        """Stop the loading animation"""
        self.loading_active = False
        if self.loading_thread:
            self.loading_thread.join(timeout=0.5)
    
    def run(self):
        """Main execution method"""
        # Show initial loading message
        print(f"{Fore.CYAN}{Style.BRIGHT}🚀 Initializing EC2 Instance Scanner...{Style.RESET_ALL}")
        time.sleep(0.5)
        
        # Get all regions
        regions = self.get_regions()
        
        if not regions:
            print("Error: Failed to retrieve AWS regions.", file=sys.stderr)
            sys.exit(1)
        
        print(f"{Fore.GREEN}✓ Found {len(regions)} AWS regions to scan{Style.RESET_ALL}")
        time.sleep(0.3)
        
        # Start loading animation
        self._start_loading()
        
        # Fetch instances from all regions in parallel
        results = []
        completed_count = 0
        
        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            # Submit all tasks
            future_to_region = {
                executor.submit(self.fetch_instances_for_region, region): region
                for region in regions
            }
            
            # Process results as they complete
            for future in as_completed(future_to_region):
                region, instances = future.result()
                completed_count += 1
                
                if instances:
                    results.append((region, instances))
                
                # Update progress (but don't interrupt the spinner)
                if completed_count % 5 == 0:  # Update every 5 regions
                    # The spinner will show progress in its messages
                    pass
        
        # Stop loading animation
        self._stop_loading()
        
        # Show completion message
        total_instances = sum(len(instances) for _, instances in results)
        print(f"{Fore.GREEN}{Style.BRIGHT}✨ Found {total_instances} instances across {len(results)} regions!{Style.RESET_ALL}\n")
        time.sleep(0.3)
        
        # Sort results by region name for consistent output
        results.sort(key=lambda x: x[0])
        
        # Display results
        if not results:
            print(f"{Fore.YELLOW}🔍 No instances found in any region. Your AWS account is instance-free!{Style.RESET_ALL}")
        else:
            for region, instances in results:
                self.process_and_display_instances(region, instances)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='List EC2 instances across all AWS regions with detailed information',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                  # List all instances with details
  %(prog)s --workers 12     # Use 12 parallel workers
  %(prog)s --no-sort        # Skip sorting by type and state
        """
    )
    
    parser.add_argument(
        '--workers', '-w',
        type=int,
        default=8,
        help='Number of parallel workers (default: 8)'
    )
    
    parser.add_argument(
        '--no-sort',
        action='store_true',
        help='Skip sorting by instance type and state'
    )
    
    args = parser.parse_args()
    
    # Validate workers
    if args.workers < 1:
        print("Error: Workers must be at least 1", file=sys.stderr)
        sys.exit(1)
    elif args.workers > 50:
        print("Warning: Using more than 50 workers may hit AWS rate limits", file=sys.stderr)
    
    # Create and run the lister
    lister = EC2Lister(
        workers=args.workers,
        no_sort=args.no_sort
    )
    
    try:
        lister.run()
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()