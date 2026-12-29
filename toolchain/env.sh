# source this to use the project's own Blood and Clang 19, and the `coal` command
_coal="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
export PATH="$_coal/compiler:$_coal/toolchain/current:$_coal/toolchain/bin:$PATH"
export BLOOD_CACHE_DIR="$HOME/.cache/coal-blood"
