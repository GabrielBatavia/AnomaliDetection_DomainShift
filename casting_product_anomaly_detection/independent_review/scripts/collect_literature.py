"""Archive primary textual sources and official code only into the review folder."""
import json,urllib.request,hashlib,time
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sources={
'patchcore_paper':'https://arxiv.org/html/2106.08265v2',
'patchcore_official':'https://raw.githubusercontent.com/amazon-science/patchcore-inspection/main/src/patchcore/patchcore.py',
'patchcore_common':'https://raw.githubusercontent.com/amazon-science/patchcore-inspection/main/src/patchcore/common.py',
'patchcore_sampler':'https://raw.githubusercontent.com/amazon-science/patchcore-inspection/main/src/patchcore/sampler.py',
'hit_milf_2023':'https://www.mdpi.com/1424-8220/23/2/988',
'lim_2025':'https://www.jkiie.org/_common/do.php?a=full&aidx=46060&b=21&bidx=4170',
'kwak_2026':'https://link.springer.com/article/10.1007/s40684-026-00871-z',
'casting_masks_readme':'https://raw.githubusercontent.com/orail-inha/Casting-impeller-dataset/main/README.md',
'public_code_readme':'https://raw.githubusercontent.com/YoNG-Zaii/Casting-Products-Defects-Detection/main/README.md',
'public_code_IF':'https://raw.githubusercontent.com/YoNG-Zaii/Casting-Products-Defects-Detection/main/Isolation%20Forest.ipynb',
'public_code_AE':'https://raw.githubusercontent.com/YoNG-Zaii/Casting-Products-Defects-Detection/main/Autoencoder.ipynb',
'mvtec_c':'https://just.ustc.edu.cn/article/cstr/32290.14.JUSTC-2022-0165',
'mvtec_ad2':'https://arxiv.org/abs/2503.21622',
'kaggle_metadata':'https://www.kaggle.com/api/v1/datasets/list?search=real-life-industrial-dataset-of-casting-product',
}
rows=[]
for name,url in sources.items():
    row={'id':name,'url':url,'access_date_local':'2026-11-30 Asia/Taipei (session date)','access_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 scientific review'})
        with urllib.request.urlopen(req,timeout=30) as resp: raw=resp.read(); row['http_status']=resp.status
        dest=R/'literature'/(name+('.py' if 'patchcore_' in name and name!='patchcore_paper' else '.txt'))
        dest.write_bytes(raw); row.update(file=str(dest.relative_to(R)),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
        if name.startswith('public_code_') and name not in ['public_code_readme']:
            nb=json.loads(raw); text='\n\n'.join(''.join(c.get('source',[])) for c in nb['cells']); (R/'literature'/(name+'_cells.txt')).write_text(text,encoding='utf-8')
    except Exception as exc: row['error']=str(exc)
    rows.append(row); print(name,row.get('http_status',row.get('error')),flush=True)
(R/'literature/source_access_log.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
