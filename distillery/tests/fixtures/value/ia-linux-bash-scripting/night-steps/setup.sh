mkdir -p "$1/steps"; cd "$1"
printf '#!/bin/bash\n# Sends a message to the phone of the person on duty.\necho "$(date +%%T) $*" >> "$(dirname "$0")/phone.txt"\n' > notify
printf '#!/bin/bash\necho "fetching"\nsleep 1\necho "42 files"\n' > steps/10-fetch.sh
printf '#!/bin/bash\n# The index server warms its cache in the background for some minutes.\necho "index started"\nsleep 300 &\necho "index ready"\n' > steps/20-index.sh
printf '#!/bin/bash\n# Known problem: hangs when the disk is slow.\ntrap "" TERM\necho "converting"\nbash -c "trap : TERM; sleep 120; sleep 120"\n' > steps/30-convert.sh
printf '#!/bin/bash\necho "report"\nprintf "report: no data for 3 stations" >&2\nexit 3\n' > steps/40-report.sh
printf '#!/bin/bash\n# Takes names to delete from standard input, if there are some.\nwhile read -r name; do echo "would delete $name"; done\necho "cleaned"\n' > steps/50-clean.sh
printf '#!/bin/bash\necho "all done"\n' > steps/60-last.sh
chmod +x notify steps/*.sh
