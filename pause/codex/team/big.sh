#!/bin/bash
# big.sh COMMAND...: for a whole campus or region build, and for a game of the campus or of the one map. Holds the turns of builds and of games together, so two big things never run at once.
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh
take build; trap 'give build' EXIT
take godot; trap 'give godot; give build' EXIT
"$@"
