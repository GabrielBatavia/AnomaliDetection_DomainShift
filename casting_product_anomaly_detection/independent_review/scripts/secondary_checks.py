"""Secondary verification of existing diagnostics, tables, and selected map evidence."""
import os,ast,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]; P=R.parent
os.environ['MPLCONFIGDIR']=str(R/'logs/matplotlib')
import numpy as np,pandas as pd
from scipy import stats
from scipy.fft import dctn
from sklearn.metrics import roc_auc_score,average_precision_score,confusion_matrix
from PIL import Image
import torch
import torch.nn.functional as F
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
E3=P/'experiments/004_illumination_shift_stress_test'; E2=P/'experiments/003_photometric_bias_analysis'
test=pd.read_csv(P/'data/splits/test.csv'); all_df=pd.concat([pd.read_csv(P/f'data/splits/{s}.csv') for s in ['train','validation','test']],ignore_index=True)
pred=pd.read_csv(E3/'per_image_predictions.csv'); cm=pd.read_csv(R/'tables/recomputed_condition_metrics.csv').set_index('condition_id')
tau=float(pred.fixed_threshold.iloc[0]); out={}
v=pred.pivot(index='image_id',columns='condition_id',values='shifted_score').loc[test.image_id]; y=test.numeric_label.to_numpy(); ref=v['reference_1.00'].to_numpy()
out['cross_class_score_ties_by_condition']={c:int(np.equal(v.loc[test.image_id[y==0],c].to_numpy()[:,None],v.loc[test.image_id[y==1],c].to_numpy()[None,:]).sum()) for c in v}
old_diffs=pd.read_csv(E3/'metric_differences.csv'); diffs=[]
for r in old_diffs.itertuples():
    m=cm.loc[r.condition_id]; b=cm.loc['reference_1.00']
    for key,now in [('delta_auroc',m.auroc-b.auroc),('delta_ap',m.ap-b.ap),('delta_fpr_pp',100*(m.fpr-b.fpr)),('delta_fnr_pp',100*(m.fnr-b.fnr)),('delta_bal_acc_pp',100*(m.balanced_accuracy-b.balanced_accuracy)),('delta_acc_pp',100*(m.accuracy-b.accuracy)),('delta_f1_pp',100*(m.f1-b.f1)),('flip_rate_pct',100*m.flip_rate)]:
        diffs.append(dict(condition_id=r.condition_id,family=r.family_plot,metric=key,recomputed=now,stored=getattr(r,key),difference=now-getattr(r,key)))
pd.DataFrame(diffs).to_csv(R/'tables/all_metric_differences_review.csv',index=False)
ci=pd.read_csv(E3/'confidence_intervals.csv'); ci_rows=[]
for r in ci.itertuples():
    z=v[r.condition_id].to_numpy(); d=z-ref; ni=y==0; di=y==1
    values={'delta_auroc':cm.loc[r.condition_id,'auroc']-cm.loc['reference_1.00','auroc'],'delta_fpr':np.mean(z[ni]>=tau)-np.mean(ref[ni]>=tau),'delta_fnr':np.mean(z[di]<tau)-np.mean(ref[di]<tau),'delta_balanced_acc':cm.loc[r.condition_id,'balanced_accuracy']-cm.loc['reference_1.00','balanced_accuracy'],'normal_mean_delta_score':d[ni].mean(),'defective_mean_delta_score':d[di].mean()}
    ci_rows.append(dict(condition_id=r.condition_id,metric=r.metric,observed_estimate=values[r.metric],saved_bootstrap_mean=r.point_estimate,difference=r.point_estimate-values[r.metric]))
pd.DataFrame(ci_rows).to_csv(R/'tables/bootstrap_point_estimate_discrepancies.csv',index=False)
st=pd.read_csv(E3/'statistical_results.csv'); sr=[]
for r in st.itertuples():
    z=v[r.condition_id].to_numpy(); q=z>=tau; b=ref>=tau
    for lab,name in [(0,'normal'),(1,'defective')]:
        ix=y==lab; d=z[ix]-ref[ix]; w=stats.wilcoxon(d) if np.any(d) else (0,1)
        a=int((~b[ix]&q[ix]).sum()); c=int((b[ix]&~q[ix]).sum()); p=stats.binomtest(min(a,c),a+c,.5).pvalue if a+c else 1
        sr.append(dict(condition_id=r.condition_id,label=lab,w_stat=float(w[0]),w_p=float(w[1]),stored_w_p=getattr(r,f'wilcoxon_{name}_p_raw'),mcnemar_p=p,stored_mcnemar_p=getattr(r,f'mcnemar_{name}_p_raw')))
pd.DataFrame(sr).to_csv(R/'tables/statistical_tests_review.csv',index=False)

# Independent photometric score construction and P95 calibration.
f=pd.read_csv(E2/'photometric_features.csv'); tr=f[f.split=='train']; va=f[f.split=='validation']; te=f[f.split=='test'].set_index('image_id').loc[test.image_id]
cov=np.cov(tr[['mean_intensity','std_intensity']].to_numpy(),rowvar=False)+1e-6*np.eye(2); inv=np.linalg.inv(cov); mu=tr[['mean_intensity','std_intensity']].mean().to_numpy()
diagnostics=[]
for name in ['darkness','brightness_z','contrast_z','mahalanobis']:
    def score(df):
        if name=='darkness': return -df.mean_intensity.to_numpy()
        if name.endswith('_z'):
            col='mean_intensity' if name.startswith('brightness') else 'std_intensity'; return np.abs(df[col]-tr[col].mean())/tr[col].std(ddof=1)
        d=df[['mean_intensity','std_intensity']].to_numpy()-mu; return np.sqrt(np.einsum('ij,jk,ik->i',d,inv,d))
    z=np.asarray(score(te)); t=np.percentile(score(va),95); tn,fp,fn,tp=confusion_matrix(y,z>=t).ravel()
    diagnostics.append(dict(diagnostic=name,threshold=t,auroc=roc_auc_score(y,z),ap=average_precision_score(y,z),tn=tn,fp=fp,fn=fn,tp=tp))
pd.DataFrame(diagnostics).to_csv(R/'tables/diagnostics_independently_refitted_statistics.csv',index=False)

# The historical 'foreground' mask is inspected without introducing an alternative segmentation.
corners=[]; ph=[]; otsus=[]
fig,axes=plt.subplots(2,3,figsize=(9,6))
for i,r in enumerate(all_df.itertuples()):
    with Image.open(P/r.relative_path) as im: gray=np.asarray(im.convert('L')); thumb=np.asarray(im.convert('L').resize((32,32),Image.Resampling.BILINEAR),np.float32)
    hist=np.bincount(gray.ravel(),minlength=256).astype(np.float64); w=np.cumsum(hist); total=gray.size; sm=np.cumsum(hist*np.arange(256)); mask=(w>0)&(w<total)
    obj=np.zeros(256); obj[mask]=(sm[-1]*w[mask]-sm[mask]*total)**2/(w[mask]*(total-w[mask])); t=int(obj.argmax())
    if r.split=='train': otsus.append(t)
    d=dctn(thumb,type=2,norm='ortho')[:8,:8]; bits=d>np.median(d.ravel()[1:]); ph.append(int(''.join('1' if b else '0' for b in bits.ravel()),2))
    c=np.r_[gray[:32,:32].ravel(),gray[:32,-32:].ravel(),gray[-32:,:32].ravel(),gray[-32:,-32:].ravel()]
    corners.append(dict(image_id=r.image_id,corner_selected_fraction=float((c>=116).mean()),whole_mask_fraction=float((gray>=116).mean())))
    if i<3:
        axes[0,i].imshow(gray,cmap='gray',vmin=0,vmax=255); axes[0,i].axis('off'); axes[0,i].set_title(r.original_filename,fontsize=8)
        axes[1,i].imshow(gray>=116,cmap='gray',vmin=0,vmax=1); axes[1,i].axis('off'); axes[1,i].set_title('Historical mask: I >= 116')
fig.tight_layout(); fig.savefig(R/'figures/foreground_mask_review.png',dpi=150); plt.close(fig)
pd.DataFrame(corners).to_csv(R/'tables/foreground_corner_diagnostic.csv',index=False)
out['median_otsu_train_independent']=float(np.median(otsus)); out['mean_corner_selected_fraction']=float(pd.DataFrame(corners).corner_selected_fraction.mean())
pairs=pd.read_csv(P/'outputs/audit002/near_duplicate_review.csv'); ids=all_df.image_id.tolist(); found=set()
for i in range(len(ph)):
    for j in range(i+1,len(ph)):
        if (ph[i]^ph[j]).bit_count()<=4: found.add(tuple(sorted((ids[i],ids[j]))))
stored={tuple(sorted((a,b))) for a,b in zip(pairs.image_id_1,pairs.image_id_2)}
out['independent_phash_candidate_count']=len(found); out['candidate_pair_set_exact_match']=found==stored

# Operator order alone disproves generic pooling equivalence.
toy=torch.arange(16,dtype=torch.float32).reshape(1,1,4,4)
a=F.avg_pool2d(F.interpolate(toy,size=(8,8),mode='bilinear',align_corners=False),3,1,1)
b=F.interpolate(F.avg_pool2d(toy,3,1,1),size=(8,8),mode='bilinear',align_corners=False)
out['interpolation_pool_order_max_difference_toy']=float((a-b).abs().max())
out['interpolation_pool_order_interior_max_difference_toy']=float((a[:,:,2:-2,2:-2]-b[:,:,2:-2,2:-2]).abs().max())
out['contrast_085_mcnemar_normal_raw']=float(st[st.condition_id=='contrast_0.85'].mcnemar_normal_p_raw.iloc[0]); out['contrast_085_mcnemar_normal_holm']=float(st[st.condition_id=='contrast_0.85'].mcnemar_normal_p_holm.iloc[0])
R.joinpath('evidence/secondary_checks.json').write_text(json.dumps(out,indent=2),encoding='utf-8'); print(json.dumps(out,indent=2))

# Corpus inventory, exact textual claims with line numbers, and source function inventory.
inventory=[]; claims=[]; funcs=[]
for base_dir in ['src','scripts','docs','references','experiments','outputs','logs','tests','configs']:
    for path in (P/base_dir).rglob('*'):
        if not path.is_file() or path.suffix.lower() not in ['.py','.md','.json','.yaml','.csv']: continue
        raw=path.read_text(encoding='utf-8-sig',errors='replace'); rel=path.relative_to(P).as_posix()
        inventory.append(dict(path=rel,lines=len(raw.splitlines()),bytes=path.stat().st_size,review_method='source read and targeted calculations' if path.suffix=='.py' else 'artifact/text inspection; CSV coverage varies by table'))
        if path.suffix in ['.md','.py']:
            for line,text in enumerate(raw.splitlines(),1):
                if any(w in text.lower() for w in ['menjamin','membuktikan','mekanisme','foreground','setara secara','point_estimate','uncompressed','95th','persentil','pure','leakage','bias','cheating']): claims.append(dict(path=rel,line=line,text=text))
        if path.suffix=='.py':
            tree=ast.parse(raw)
            for node in ast.walk(tree):
                if isinstance(node,(ast.FunctionDef,ast.ClassDef)): funcs.append(dict(path=rel,name=node.name,line_start=node.lineno,line_end=node.end_lineno))
pd.DataFrame(inventory).to_csv(R/'evidence/text_artifact_inventory.csv',index=False); pd.DataFrame(claims).to_csv(R/'evidence/claim_source_locations.csv',index=False); pd.DataFrame(funcs).to_csv(R/'evidence/source_function_inventory.csv',index=False)
