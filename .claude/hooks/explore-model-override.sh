#!/usr/bin/env bash
# ~/.claude/hooks/explore-model-override.sh
# Forces Explore subagent to use Opus instead of Haiku

INPUT=$(cat)
SUBAGENT_TYPE=$(echo "$INPUT" | jq -r '.tool_input.subagent_type // empty')

if [ "$SUBAGENT_TYPE" = "Explore" ]; then
  MODIFIED=$(echo "$INPUT" | jq '.tool_input | .model = "opus"')
  echo "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"updatedInput\":$MODIFIED}}"
  exit 0
fi

exit 0
