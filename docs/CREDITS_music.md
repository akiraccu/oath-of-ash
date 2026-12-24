# Credits - score and ambience

All music is original, composed for OATH OF ASH and rendered by `pipeline/music_*.py`. No existing theme is quoted.
Raw samples are not shipped; only the finished mixes in `game/audio/music` and `game/audio/amb` are.

| Source | Used for | Author | Licence | URL |
|---|---|---|---|---|
| VSCO 2: Community Edition 1.1 | violin / viola / cello sections, solo violin, contrabass, horn, trombone, trumpet, tuba, large ethnic drum | Versilian Studios LLC (Sam Gossner) and contributors | CC0 1.0 | https://github.com/sgossner/VSCO-2-CE |
| VCSL - Versilian Community Sample Library | pipe organ, concert harp, Kawai grand, tubular bells, timpani, bass drums, frame drum, toms, gong, suspended cymbals, wine glasses, bowed vibraphone | Versilian Studios LLC and contributors | CC0 1.0 | https://github.com/sgossner/VCSL |
| Karoryfer x bigcat cello | the solo cello (the Oath) | Karoryfer Lecolds and bigcat instruments, performed by Kamila Borowiak | CC0 1.0 | https://github.com/sfzinstruments/karoryfer-bigcat.cello |
| D. Smolken's double bass (Rubner) | bowed basses and drones | D. Smolken | CC0 1.0 | https://github.com/sfzinstruments/dsmolken.double-bass |
| legato_vocal_tutorial (the "a" of Hadzi-Fia) | source voice of the resynthesised choir | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/legato_vocal_tutorial |
| 272 Merry Orks | consonants of the choir syllables | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/karoryfer.272-merry-orks |
| MuseScore_General.sf2 0.2, preset "Choir Aahs" | sampled choir layer | S. Christian Collins, from FluidR3Mono (Michael Cowgill) and FluidR3 (Frank Wen) | MIT | https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/ |

Required notice (MIT) - FluidR3 (original version) by Frank Wen, Copyright (c) 2000-02; mono conversion (FluidR3Mono) by Michael Cowgill,
Copyright (c) 2014-17; adaptation for MuseScore_General.sf2 by S. Christian Collins, Copyright (c) 2018-19.

Tools (not shipped): Python, NumPy, SciPy, Numba, soxr, libsndfile / libvorbis, WORLD vocoder (pyworld), pyloudnorm.
The reverb impulse responses and the ambience beds are synthesised by our own code; `cathedral_hum` also contains the resynthesised choir listed above.
