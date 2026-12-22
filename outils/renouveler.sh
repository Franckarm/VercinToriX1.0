# 0.939 : tout refaire après une retouche du compilateur : le prélude, le runtime et Ogmios recopiés, les mots (point fixe), la
# signature que porte l'outil, la machine Rust reconstruite
set -eo pipefail
cd $(cd "$(dirname "$0")/.." && pwd)
python3 vtxc/prelude128.py
python3 vtxc/runtime_x64.py
python3 vtxc/ogmios_embarque.py
cd vtx-rs
./target/release/lugus renouveler ../vtxc/vtxc128.vtx | tail -1
cp ../vtxc/vtxc128.mots vtxc128.mots
python3 ../vtxc/signature_vtx.py
./target/release/vtx64 renouveler ../vtxc/vtxc64.vtx | tail -1
cp vtxc64.mots ../vtxc/vtxc64.mots
cargo build --release 2>&1 | tail -1
