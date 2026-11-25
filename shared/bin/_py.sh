# Shared by the bin/ launchers: find the plugin root and the bundled Python package.
# A release build copies the SpecItOut package into lib/specitout (scripts/build_plugin.sh);
# a development checkout points SPECITOUT_SRC at <repo>/python instead.
SELF="$0"
while [ -L "$SELF" ]; do
  LINK=$(readlink "$SELF")
  case "$LINK" in /*) SELF="$LINK" ;; *) SELF="$(dirname "$SELF")/$LINK" ;; esac
done
PLUGIN_ROOT=$(cd "$(dirname "$SELF")/.." && pwd)
PYTHON_BIN="${SPECITOUT_PYTHON:-$(command -v python3)}"
if [ -d "$PLUGIN_ROOT/lib/specitout" ]; then
  PYTHONPATH="$PLUGIN_ROOT/lib${PYTHONPATH:+:$PYTHONPATH}"
elif [ -n "$SPECITOUT_SRC" ]; then
  PYTHONPATH="$SPECITOUT_SRC${PYTHONPATH:+:$PYTHONPATH}"
fi
export PYTHONPATH
