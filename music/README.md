# Music

`dark-pulse.mp3`: original dark suspense track (D minor, 108 BPM, 2 min 22 s, loops cleanly).
Made from scratch by `compose.py` (`python3 compose.py out.wav`); no samples or melodies from any other song.

It plays under the voices, about 16 dB quieter than them, with the final mix at -14 LUFS.

`source/reference-audio.m4a.enc`: the reference short's sound, locked (AES-256) with the `MUSIC_KEY` secret.
`reference-bed.mp3.enc` (made by the first HD run): its background music with the narration taken out, locked the same way.
Unlock with `MUSIC_KEY=... bash v8-whistle-town/ci/crypt.sh dec IN OUT`.
