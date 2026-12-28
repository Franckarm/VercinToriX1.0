# La machine témoin, en Rust

Elle joue les mots de Lugus (128 bits) sans rien savoir du code machine écrit par vtx : si les deux donnent la même sortie, aucun des deux ne s'est trompé seul. Aucune bibliothèque externe.
Pour se servir de vtx, elle ne sert pas.

```
cd vtx-rs
cargo build --release
```

- `lugus PROG.vtx [ENTRÉES]` compile avec vtxc128 (embarqué) et joue ; `lugus compiler PROG.vtx MOTS` ; `lugus forger PROG.vtx --x64 -o PROG` ; `lugus aide`.
- `taranis` : la sonde de la carte graphique.

Les machines de 32 et de 64 bits et l'ancien atelier ont été retirés dans la 0.9 ; ils sont dans l'histoire de git.
