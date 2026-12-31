"""Read the three assets of a root-managed installed generation once."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import MappingProxyType


def main():
    root = Path(__file__).resolve().parent
    spec = spec_from_file_location("public_server", root/"server.py")
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    folder = root/"app/personal-web3"
    files = {mod.BASE + f.relative_to(folder).as_posix():f.read_bytes()
             for f in folder.rglob("*") if f.is_file() and not f.is_symlink()}
    if len(files) != 3 or mod.BASE+"index.html" not in files:
        raise ValueError("unexpected Web3 inventory")
    files[mod.BASE] = files[mod.BASE+"index.html"]
    with mod.preview(MappingProxyType(files),48723) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
