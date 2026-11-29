# Aether, packaged for Auxo

[Aether](https://github.com/rxvy-dev/aether) is rxvy's IDE. `packages/build-xbps.sh` builds it into
Auxo's own repository (it's in the App Store and the `dev` app bundle), from the commit in
`AETHER_REF`, with `axo-buddy.patch` on top: Aether tells Axo how each build went, so Axo can point
at the error and say what it probably means (`aether/axo.py`, Preferences → Editor → "Axo watches
my builds"). When the patch is merged into Aether itself, drop it and move `AETHER_REF` forward.
