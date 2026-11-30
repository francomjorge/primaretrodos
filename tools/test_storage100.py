from pathlib import Path
import tempfile, subprocess
header=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    (p/"test.cpp").write_text('#include "storage100.h"\nint main(int argc,char** argv){return prismaStorageInit(argv[1])?0:1;}\n')
    subprocess.run(["g++","-std=c++11","-I"+str(header),str(p/"test.cpp"),"-o",str(p/"test")],check=True)
    sd=p/"sd";sd.mkdir()
    (sd/"DOS").mkdir()
    game=sd/"DOS"/"GAME.EXE";game.write_bytes(b"original")
    for _ in range(2): subprocess.run([str(p/"test"),str(sd)],check=True)
    assert game.read_bytes()==b"original"
    assert (sd/"PRISMA"/"engines").is_dir()
    assert (sd/"INBOX").is_dir()
    bad=p/"bad";bad.mkdir();(bad/"PRISMA").write_bytes(b"keep")
    assert subprocess.run([str(p/"test"),str(bad)]).returncode==1
    assert (bad/"PRISMA").read_bytes()==b"keep"
    assert subprocess.run([str(p/"test"),str(p/"missing")]).returncode==1
print("Storage bootstrap tests passed")
