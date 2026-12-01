#!/usr/bin/env python3
"""Generate the SD catalog ZIP from the 16 screenshots selected in chat.
Usage: python tools/package_catalog50.py path/to/downloaded/screenshots
Requires Pillow (pip install Pillow). Does not modify the original images."""
from pathlib import Path
import json,sys,zipfile,io
from PIL import Image,ImageOps
# File names preserve original uploads; alternatively save a source as <id>.jpeg.
GAMES=[
("DOS","carmen","A7271A44-850C-43AA-8068-039F78A130D5.jpeg","Carmen Sandiego",1985,"Investigacion","Investiga pistas por el mundo y captura a los ladrones de V.I.L.E."),
("DOS","prince","3DDD00CD-8161-4F18-BB73-99EC63A137A3.jpeg","Prince of Persia",1990,"Plataformas","Escapa del calabozo y rescata a la princesa antes de que termine el tiempo."),
("DOS","streetrod2","22048AE7-C5DD-4C88-A045-B6DF994B0156.jpeg","Street Rod 2",1991,"Automovilismo","Compra y prepara autos clasicos para ganar carreras callejeras."),
("DOS","wolf3d","BEAD4C80-A951-4E99-A377-E6BE1F27D5F0.jpeg","Wolfenstein 3D",1992,"Accion FPS","Explora laberintos, encuentra secretos y escapa del castillo."),
("SCUMMVM","maniac","99E1FEF2-5665-4869-ADCF-EBE604A72507.jpeg","Maniac Mansion",1987,"Aventura grafica","Explora una mansion misteriosa con un grupo de amigos y rescata a Sandy."),
("SCUMMVM","loom","FF866158-F53A-43C8-A438-CBCC605903CE.jpeg","Loom",1990,"Fantasia","Bobbin descubre melodias capaces de transformar su mundo."),
("SCUMMVM","monkey","D0933146-FCAA-4693-A711-AA19A98EE235.jpeg","The Secret of Monkey Island",1990,"Aventura grafica","Conviertete en pirata y enfrenta al fantasma LeChuck."),
("SCUMMVM","monkey2","1A1C7A7D-26EA-4DF5-BAC8-4940B930631E.jpeg","Monkey Island 2: LeChuck's Revenge",1991,"Aventura grafica","Busca el legendario tesoro Big Whoop entre piratas y vudu."),
("SCUMMVM","atlantis","07E36198-8C81-4593-9BB6-327B073CF419.jpeg","Indiana Jones and the Fate of Atlantis",1992,"Aventura grafica","Indy y Sophia investigan el misterio de la Atlantida."),
("SCUMMVM","tentacle","F62EA6D7-66A7-4B7B-BEDA-BE088E9AB931.jpeg","Day of the Tentacle",1993,"Aventura grafica","Tres amigos viajan en el tiempo para detener al Tentaculo Purpura."),
("SCUMMVM","samnmax","E9B52187-6ED6-442E-83F6-372D2B54ED28.jpeg","Sam & Max Hit the Road",1993,"Aventura grafica","Dos detectives recorren Estados Unidos tras la pista de un pie grande."),
("SCUMMVM","dig","C1B9AA7C-FF81-4DFC-AA51-8EFF6907C96F.jpeg","The Dig",1995,"Ciencia ficcion","Una mision espacial conduce a un mundo alienigena lleno de enigmas."),
("NES","mario","D6FE8BBC-144B-4319-8540-BFBDB4AB96D4.jpeg","Super Mario Bros.",1985,"Plataformas","Recorre el Reino Champinon y rescata a la princesa."),
("NES","mario3","D54260E0-FBBA-4D77-B8FE-48C797C7DB1F.jpeg","Super Mario Bros. 3",1988,"Plataformas","Ocho mundos, trajes especiales y secretos por descubrir."),
("NES","tetris","860F07E5-55C7-41D9-8CB1-DB0FDE1231D5.jpeg","Tetris",1989,"Puzle","Encastra piezas, completa lineas y supera tu puntuacion."),
("NES","64in1","D8A28F2F-3919-4E09-A395-60682603FD49.jpeg","64-in-1",None,"Multicartucho","Coleccion de juegos clasicos de ocho bits en un solo cartucho.")
]
def build(folder,out):
    files=[]
    for cat,id,name,*_ in GAMES:
        candidates=[folder/name,folder/(id+".jpeg"),folder/(id+".jpg"),folder/(id+".png")]
        path=next((p for p in candidates if p.is_file()),None)
        if not path:raise FileNotFoundError(name)
        files.append(path)
    index=[]
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for row,path in zip(GAMES,files):
            cat,id,_,title,year,genre,desc=row
            with Image.open(path) as source:
                im=ImageOps.exif_transpose(source).convert("RGB")
                if id=="64in1" and im.width==1073 and im.height==860:
                    im=im.crop((1,39,1072,859))
                im=ImageOps.contain(im,(320,240),Image.Resampling.NEAREST)
                canvas=Image.new("RGB",(320,240))
                canvas.paste(im,((320-im.width)//2,(240-im.height)//2))
                b=io.BytesIO();canvas.save(b,format="PNG",optimize=True)
            prefix=f"PRISMA/catalog/{cat}/{id}"
            z.writestr(prefix+".png",b.getvalue())
            info=dict(id=id,category=cat,title=title,year=str(year) if year else "",genre=genre,description=desc,image=id+".png")
            z.writestr(prefix+".json",json.dumps(info,ensure_ascii=True,indent=2))
            index.append(info)
        z.writestr("PRISMA/catalog/catalog.json",json.dumps(index,indent=2))
        z.writestr("PRISMA/catalog/LEEME.txt","Extraer en la raiz de la SD.\nCada juego compatible toma <id>.png y <id>.json de su categoria.\nEl indice global es informativo; no limita nuevos juegos.\nPNG RGB 320x240, no entrelazado.\n")
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert sum(n.endswith(".png") for n in z.namelist())==16
        for n in z.namelist():
            if n.endswith(".png"):
                with Image.open(io.BytesIO(z.read(n))) as im:assert im.size==(320,240) and im.mode=="RGB"
    print(out)
if __name__=="__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else Path("PRISMA-catalog-SD.zip"))
