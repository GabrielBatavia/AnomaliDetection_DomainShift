"""Independently decode original collection, verify hashes and selected image statistics."""
import os,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]; P=R.parent
os.environ['MPLCONFIGDIR']=str(R/'logs/matplotlib')
import numpy as np
import pandas as pd
from PIL import Image,ImageOps,ImageDraw
from scipy.stats import entropy
df=pd.concat([pd.read_csv(P/f'data/splits/{s}.csv') for s in ['train','validation','test']],ignore_index=True)
feat=pd.read_csv(P/'experiments/003_photometric_bias_analysis/photometric_features.csv').set_index('image_id')
rows=[]; pixel_hashes=[]; errors=[]
for r in df.itertuples():
    path=P/r.relative_path
    try:
        with Image.open(path) as im: a=np.asarray(im.convert('RGB')); fmt=im.format; mode=im.mode
        gray=a[:,:,0]; hist=np.bincount(gray.ravel(),minlength=256); mask=gray>=116
        ph=hashlib.sha256(a.tobytes()).hexdigest(); pixel_hashes.append(ph)
        saved=feat.loc[r.image_id]
        rows.append(dict(image_id=r.image_id,file_hash_match=hashlib.sha256(path.read_bytes()).hexdigest()==r.sha256,pixel_hash_match=ph==r.decoded_pixel_hash,width=a.shape[1],height=a.shape[0],mode=mode,format=fmt,channels_identical=bool(np.array_equal(a[:,:,0],a[:,:,1]) and np.array_equal(a[:,:,0],a[:,:,2])),mean_diff=float(gray.mean()-saved.mean_intensity),sd_diff=float(gray.std()-saved.std_intensity),entropy_diff=float(entropy(hist,base=2)-saved.histogram_entropy),fg_mean_diff=float(gray[mask].mean()-saved.fg_mean_intensity),foreground_fraction=float(mask.mean())))
    except Exception as e: errors.append({'path':str(path),'error':str(e)})
out=pd.DataFrame(rows); out.to_csv(R/'tables/raw_image_verification.csv',index=False)
summary={'images':len(out),'errors':errors,'file_hash_mismatches':int((~out.file_hash_match).sum()),'decoded_hash_mismatches':int((~out.pixel_hash_match).sum()),'duplicate_decoded_pixels':len(pixel_hashes)-len(set(pixel_hashes)),'all_512':bool(((out.width==512)&(out.height==512)).all()),'all_channels_identical':bool(out.channels_identical.all()),'max_abs_photometric_discrepancies':{c:float(out[c].abs().max()) for c in ['mean_diff','sd_diff','entropy_diff','fg_mean_diff']}}
R.joinpath('evidence/raw_image_verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
# Contact sheet: extremes, baseline errors, and two repeated-capture candidates.
base=pd.read_csv(P/'experiments/001_patchcore_baseline/predictions.csv'); selected=[]
for label in [0,1]:
    sub=df[df.numeric_label==label].set_index('image_id').join(feat[['mean_intensity']])
    selected.extend(sub.sort_values('mean_intensity').head(2).index); selected.extend(sub.sort_values('mean_intensity').tail(2).index)
selected.extend(base[base.numeric_label!=base.predicted_label].head(4).image_id)
ids=list(dict.fromkeys(selected)); lookup=df.set_index('image_id'); canvas=Image.new('RGB',(4*260,((len(ids)+3)//4)*290),'white'); draw=ImageDraw.Draw(canvas)
for i,k in enumerate(ids):
    r=lookup.loc[k]; im=Image.open(P/r.relative_path).convert('RGB').resize((256,256)); x=(i%4)*260; y=(i//4)*290; canvas.paste(im,(x,y)); draw.text((x+3,y+258),f"{r.ground_truth_class}: {r.original_filename}",fill='black')
canvas.save(R/'figures/reviewer_raw_contact_sheet.png')
print(json.dumps(summary,indent=2))
