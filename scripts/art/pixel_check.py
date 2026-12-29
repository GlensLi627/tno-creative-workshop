"""Read-only native pixel mark validation, with optional strict source palette."""
from pathlib import Path
from PIL import Image
import argparse
import json

def palette(path,strict):
    with Image.open(path) as im:
        if strict and (im.mode!='RGBA' or im.format!='PNG'):
            raise ValueError(f'{path}: RGBA PNG required')
        rgba=im.convert('RGBA')
        alpha=rgba.getchannel('A').histogram()
        if strict and (not min(alpha[0],alpha[255]) or sum(alpha[1:255])):
            raise ValueError(f'{path}: expected hollow / binary alpha, partial={sum(alpha[1:255])}')
        colors={px[:3] for px in (rgba.get_flattened_data() if hasattr(rgba,'get_flattened_data') else rgba.getdata()) if px[3]==255}
        if not colors:raise ValueError(f'{path}: no opaque color')
        return rgba.size,colors

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('png',nargs='+',type=Path)
    p.add_argument('--size',metavar=('W','H'),nargs=2,type=int)
    p.add_argument('--source',type=Path,help='Check opaque colors against one reference per run')
    a=p.parse_args()
    allowed=palette(a.source,False)[1] if a.source else None
    for f in a.png:
        size,colors=palette(f,True)
        if a.size and size!=tuple(a.size):p.error(f'{f}: unexpected size {size}')
        if allowed and colors-allowed:p.error(f'{f}: {len(colors-allowed)} colors outside reference')
        print(json.dumps(dict(file=f.name,width=size[0],height=size[1],colors=len(colors),alpha=[0,255],checked_palette=bool(allowed))))
if __name__=='__main__':main()
