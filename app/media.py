"""Local-only image diagnostics. Do not expose embedded GPS or device identifiers."""
import io
from PIL import Image,ImageOps,UnidentifiedImageError
from fastapi import HTTPException


def decode(file):
    data=file.file.read(5*1024*1024+1)
    if len(data)>5*1024*1024:
        raise HTTPException(413,'Maximum file size is 5 MiB.')
    try:
        with Image.open(io.BytesIO(data),formats=['PNG','JPEG','WEBP']) as im:
            w,h=im.size
            if w*h>12_000_000 or max(w,h)>8000:
                raise HTTPException(413,'Limit images to 12 MP and 8,000 pixels per side.')
            if getattr(im,'n_frames',1)!=1:
                raise HTTPException(422,'Use a single still image.')
            details=dict(width=w,height=h,format=im.format,exif=bool(im.getexif()))
            rgba=ImageOps.exif_transpose(im).convert('RGBA')
            bg=Image.new('RGB',rgba.size,'white')
            bg.paste(rgba,mask=rgba.getchannel('A'))
            return bg,details,data
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError,ValueError) as exc:
        raise HTTPException(422,'Please use a readable PNG, JPEG or WebP.') from exc


def signature(im):
    gray=im.convert('L').resize((17,16),Image.Resampling.LANCZOS)
    pix=gray.load()
    return [pix[x,y]>pix[x+1,y] for y in range(16) for x in range(16)]


def compare(first,second):
    a,ma,da=decode(first)
    b,mb,db=decode(second)
    sa,sb=signature(a),signature(b)
    distance=sum(l!=r for l,r in zip(sa,sb))
    flat=any(min(sum(s),256-sum(s))<5 for s in [sa,sb])
    return dict(first=ma,second=mb,identical_bytes=da==db,distance=distance,bits=256,
                low_detail=flat,notice='Low distances can arise from simple layouts. Cropping or rotation can change the result. This cannot prove origin, date or authenticity.')
