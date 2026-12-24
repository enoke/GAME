#!/bin/bash
# heavy.sh COMMAND...: runs something that needs much memory (a build, many tests) when nobody else does.
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh
take build; trap 'give build' EXIT
"$@"
