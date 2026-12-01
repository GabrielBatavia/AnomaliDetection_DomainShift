"""Read historical artifacts; write only reviewer-owned secondary analyses."""
import os
os.environ['MPLCONFIGDIR'] = str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'logs' / 'matplotlib')
import json, hashlib, platform
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
from scipy import stats
from sklearn import metrics
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parents[1]
P = R.parent
E1 = P/'experiments/001_patchcore_baseline'
E2 = P/'experiments/003_photometric_bias_analysis'
E3 = P/'experiments/004_illumination_shift_stress_test'
rng = np.random.default_rng(20261130)
def save(name, value):
    (R/'evidence'/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)),encoding='utf-8')
def table(name, rows):
    pd.DataFrame(rows).to_csv(R/'tables'/name,index=False)
def calc(y,s,t):
    y=np.asarray(y,int); s=np.asarray(s,float); q=s>=t
    tn,fp,fn,tp=metrics.confusion_matrix(y,q,labels=[0,1]).ravel()
    return dict(auroc=metrics.roc_auc_score(y,s),ap=metrics.average_precision_score(y,s),accuracy=(tn+tp)/len(y),balanced_accuracy=(tn/(tn+fp)+tp/(tp+fn))/2,precision=tp/(tp+fp) if tp+fp else 0,recall=tp/(tp+fn),specificity=tn/(tn+fp),f1=2*tp/(2*tp+fp+fn),fpr=fp/(tn+fp),fnr=fn/(tp+fn),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp))
def holm(ps):
    ps=np.asarray(ps,float); order=np.argsort(ps); v=np.maximum.accumulate(ps[order]*(len(ps)-np.arange(len(ps))))
    out=np.empty(len(ps)); out[order]=np.minimum(1,v); return out
def wilson(k,n):
    z=stats.norm.ppf(.975); den=1+z*z/n; c=(k/n+z*z/(2*n))/den; h=z*np.sqrt(k/n*(1-k/n)/n+z*z/(4*n*n))/den
    return [c-h,c+h]
splits={s:pd.read_csv(P/f'data/splits/{s}.csv') for s in ['train','validation','test']}
all_df=pd.concat(splits.values(),ignore_index=True)
test=splits['test'].set_index('image_id')
base=pd.read_csv(E1/'predictions.csv').set_index('image_id').loc[test.index]
val=pd.read_csv(E1/'validation_scores.csv').set_index('image_id').loc[splits['validation'].image_id]
tau=json.loads((P/'outputs/audit002/heatmap_scale_config.json').read_text())['tau_validation_95th']
y=test.numeric_label.to_numpy(); s=base.anomaly_score.to_numpy(); baseline=calc(y,s,tau)
pred=pd.read_csv(E3/'per_image_predictions.csv')
conditions=list(pred.condition_id.unique())
wide=pred.pivot(index='image_id',columns='condition_id',values='shifted_score').loc[test.index]
ref=wide['reference_1.00'].to_numpy(); refq=ref>=tau
checks={'split_counts':{k:dict(v.numeric_label.value_counts().sort_index()) for k,v in splits.items()},'split_id_duplicates':int(all_df.image_id.duplicated().sum()),'baseline_rows':len(base),'label_mismatches':int((base.numeric_label!=test.numeric_label).sum()),'baseline_nonfinite':int((~np.isfinite(s)).sum()),'baseline_prediction_mismatches':int(((s>=tau)!=base.predicted_label).sum()),'exp003_rows':len(pred),'exp003_conditions':conditions,'exp003_duplicate_keys':int(pred.duplicated(['image_id','condition_id']).sum()),'exp003_nonfinite':int((~np.isfinite(pred.shifted_score)).sum()),'exp003_cartesian_complete':bool(len(pred)==len(test)*15 and not wide.isna().any().any()),'exp003_ids_match':set(wide.index)==set(test.index),'exp003_label_mismatches':int((pred.numeric_label.to_numpy()!=pred.image_id.map(test.numeric_label).to_numpy()).sum()),'exp003_prediction_mismatches':int(((pred.shifted_score>=tau)!=pred.shifted_pred).sum()),'reference_max_abs_diff_5dp_baseline':float(np.max(np.abs(ref-s))),'threshold_full_precision':tau,'threshold_saved_exp001':json.loads((E1/'threshold.json').read_text())['threshold_value'],'threshold_from_rounded_val_linear':float(np.percentile(val.anomaly_score,95)),'validation_rejections':int((val.anomaly_score>=tau).sum())}
checks['manifest_hash_duplicates_original']={col:int(all_df[col].duplicated().sum()) for col in ['sha256','decoded_pixel_hash']}
checks['all_original_collection']=bool(all_df.dataset_collection.eq('casting_512x512').all())
checks['split_reconstruction_match']=bool(all_df.image_id.nunique()==1300 and not set(splits['train'].image_id)&set(splits['test'].image_id))
rows=[]; summaries=[]; assoc=[]; transitions=[]
feat=pd.read_csv(E2/'photometric_features.csv').set_index('image_id')
stored_metrics=pd.read_csv(E3/'condition_metrics.csv').drop_duplicates('condition_id').set_index('condition_id')
diffs=[]
for cid in conditions:
    a=wide[cid].to_numpy(); q=a>=tau; delta=a-ref
    m=calc(y,a,tau); rows.append(dict(condition_id=cid,flip_rate=np.mean(q!=refq),delta_auroc=m['auroc']-baseline['auroc'],delta_fpr_pp=100*(m['fpr']-baseline['fpr']),**m))
    for key,value in m.items():
        if key in stored_metrics.columns:
            diffs.append(dict(condition_id=cid,metric=key,recomputed=value,stored=float(stored_metrics.loc[cid,key]),difference=value-float(stored_metrics.loc[cid,key])))
    for label in [0,1]:
        mask=y==label; b=ref[mask]; v=a[mask]; d=delta[mask]
        sub=pred[(pred.condition_id==cid)&(pred.numeric_label==label)].set_index('image_id').loc[test.index[mask]]
        summaries.append(dict(condition_id=cid,label=label,n=mask.sum(),baseline_mean=b.mean(),shifted_mean=v.mean(),baseline_sd=b.std(ddof=1),shifted_sd=v.std(ddof=1),mean_delta=d.mean(),median_delta=np.median(d),min_delta=d.min(),max_delta=d.max(),fraction_delta_positive=np.mean(d>0),baseline_q95=np.quantile(b,.95),shifted_q95=np.quantile(v,.95),within_class_rank_rho=stats.spearmanr(b,v).statistic))
        b01=int(((~refq[mask])&q[mask]).sum()); b10=int((refq[mask]&(~q[mask])).sum())
        transitions.append(dict(condition_id=cid,label=label,pred0_to_1=b01,pred1_to_0=b10,mcnemar_p=stats.binomtest(min(b01,b10),b01+b10,.5).pvalue if b01+b10 else 1))
        if cid!='reference_1.00':
            for f,x in [('baseline_score',b),('mean_intensity',feat.loc[test.index[mask],'mean_intensity']),('std_intensity',feat.loc[test.index[mask],'std_intensity']),('clip_high',sub.clip_high),('clip_low',sub.clip_low)]:
                x=np.asarray(x)
                if np.ptp(x)>0:
                    cr=stats.spearmanr(x,d)
                    assoc.append(dict(condition_id=cid,label=label,predictor=f,spearman_rho=cr.statistic,p_raw=cr.pvalue))
table('recomputed_condition_metrics.csv',rows); table('metric_comparison.csv',diffs)
table('score_distribution_review.csv',summaries); table('prediction_transitions_review.csv',transitions)
assoc=pd.DataFrame(assoc); assoc['p_holm_exploratory_family']=holm(assoc.p_raw); table('sensitivity_associations.csv',assoc)

# Resample existing scores, retaining the same source image in reference and shifted condition.
ni=np.flatnonzero(y==0); di=np.flatnonzero(y==1)
boots=3000; bn=rng.integers(len(ni),size=(boots,len(ni))); bd=rng.integers(len(di),size=(boots,len(di)))
base_aucs=[]
for i in range(boots):
    ix=np.r_[ni[bn[i]],di[bd[i]]]; base_aucs.append(metrics.roc_auc_score(y[ix],ref[ix]))
uncertainty={'baseline_auroc_bootstrap95':np.quantile(base_aucs,[.025,.975]).tolist(),'fpr_wilson95':wilson(10,89),'fnr_wilson95':wilson(6,781),'assumptions':'IID image resampling, conditional on one split, backbone and memory bank; physical capture dependence unresolved','bootstrap_seed':20261130,'bootstrap_resamples':boots}
v=val.anomaly_score.to_numpy(); thresholds=np.percentile(v[rng.integers(len(v),size=(20000,len(v)))],95,axis=1)
uncertainty['threshold_bootstrap95_rounded_input']=np.quantile(thresholds,[.025,.975]).tolist()
uncertainty['threshold_percentile_methods']={method:float(np.percentile(v,95,method=method)) for method in ['linear','lower','higher','nearest','midpoint']}
uncertainty['upper_order_scores']=np.sort(v)[-10:].tolist()
uncertainty['binomial_p_ge10_if_known_FPR_05']=float(stats.binom.sf(9,89,.05))
uncertainty['fisher_val_test_FPR_two_sided']=stats.fisher_exact([[4,76],[10,79]]).pvalue
uncertainty['fisher_caveat']='Descriptive only: validation rejections are constrained by calibration; not an independent Bernoulli sample at an externally fixed threshold.'
uncertainty['iid_order_stat_predictive_P_test_FP_ge10_bounds']=[float(stats.betabinom.sf(9,89,4,77)),float(stats.betabinom.sf(9,89,5,76))]
# P95 linear lies between order statistics 76 and 77 of 80, not a population guarantee.
uncertainty['population_tail95_bounds_order_76_77']={'tail_at_X76_beta95':stats.beta.ppf([.025,.975],5,76).tolist(),'tail_at_X77_beta95':stats.beta.ppf([.025,.975],4,77).tolist()}
lo,hi=uncertainty['threshold_bootstrap95_rounded_input']
uncertainty['descriptive_test_FPR_at_bootstrap_tau_endpoints']=[float(np.mean(ref[ni]>=lo)),float(np.mean(ref[ni]>=hi))]
save('metric_and_integrity_checks.json',checks); save('baseline_independent_metrics.json',baseline); save('uncertainty.json',uncertainty)
cis=[]
for cid in ['brightness_0.60','brightness_1.10','brightness_1.40','contrast_0.85']:
    a=wide[cid].to_numpy(); aucs=[]; fprs=[]
    for i in range(boots):
        ix=np.r_[ni[bn[i]],di[bd[i]]]
        aucs.append(metrics.roc_auc_score(y[ix],a[ix])-base_aucs[i]); fprs.append(np.mean(a[ni[bn[i]]] >= tau)-np.mean(ref[ni[bn[i]]] >=tau))
    for key,vals,point in [('delta_auroc',aucs,metrics.roc_auc_score(y,a)-metrics.roc_auc_score(y,ref)),('delta_fpr',fprs,np.mean(a[ni]>=tau)-np.mean(ref[ni]>=tau))]:
        cis.append(dict(condition_id=cid,metric=key,point_estimate=point,ci95_low=np.quantile(vals,.025),ci95_high=np.quantile(vals,.975)))
table('paired_bootstrap_review.csv',cis)
prevalences=[]
for pi in [.001,.01,.05,.1,781/870]:
    tpr=775/781; fpr=10/89; reject=pi*tpr+(1-pi)*fpr
    prevalences.append(dict(hypothetical_prevalence=pi,precision=pi*tpr/reject,rejection_rate=reject,assumption='Fixed measured TPR/FPR transported hypothetically; not factory measurements'))
table('hypothetical_prevalence.csv',prevalences)

# Candidate graph is a sensitivity grouping, never verified component identity.
pairs=pd.read_csv(P/'outputs/audit002/near_duplicate_review.csv')
graphs=[]; sensitivities=[]; membership=[]
for name,edges in [('all_phash_candidates',pairs),('strong_candidates',pairs[pairs.classification.str.startswith('Strong')])]:
    parent={k:k for k in all_df.image_id}
    def find(a):
        while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
        return a
    for a,b in zip(edges.image_id_1,edges.image_id_2):
        aa,bb=find(a),find(b); parent[aa]=bb
    groups={k:find(k) for k in parent}; counts=Counter(groups.values())
    train_groups={groups[k] for k in splits['train'].image_id}
    affected=[k for k in test.index if groups[k] in train_groups]
    keep=~test.index.isin(affected)
    graphs.append(dict(graph=name,edges=len(edges),nontrivial_components=sum(n>1 for n in counts.values()),largest_component=max(counts.values()),test_images_connected_to_train=len(affected),normal_test_connected_to_train=int(test.loc[affected].numeric_label.eq(0).sum()),defective_test_connected_to_train=int(test.loc[affected].numeric_label.eq(1).sum())))
    sensitivities.append(dict(scenario=name,removed_test_images=len(affected),remaining_normal=int((y[keep]==0).sum()),remaining_defective=int((y[keep]==1).sum()),**calc(y[keep],ref[keep],tau)))
    for k in test.index: membership.append(dict(graph=name,image_id=k,component=groups[k],component_size=counts[groups[k]],connected_to_train=groups[k] in train_groups))
table('candidate_graph_summary.csv',graphs); table('leakage_sensitivity_existing_predictions.csv',sensitivities); table('candidate_graph_membership.csv',membership)

# Per-image vulnerability, excluding all-reject conditions so the diagnostic can discriminate.
nontriv=[c for c in conditions if c not in ['reference_1.00','brightness_1.25','brightness_1.40','contrast_1.30']]
qwide=wide>=tau
vul=pd.DataFrame({'image_id':test.index,'numeric_label':y,'baseline_score':ref,'baseline_pred':refq.astype(int),'rejection_count_11_nonsaturated_conditions':qwide[nontriv].sum(axis=1).to_numpy(),'rejection_count_all_15':qwide.sum(axis=1).to_numpy(),'max_abs_delta':np.max(np.abs(wide.to_numpy()-ref[:,None]),axis=1)})
table('individual_vulnerability.csv',vul)
vn=vul[vul.numeric_label==0]
save('new_insight_statistics.json',{'nontrivial_condition_ids':nontriv,'normal_rejection_count_distribution':dict(vn.rejection_count_11_nonsaturated_conditions.value_counts().sort_index()),'mean_rejection_count_baseline_FP':vn[vn.baseline_pred==1].rejection_count_11_nonsaturated_conditions.mean(),'mean_rejection_count_baseline_TN':vn[vn.baseline_pred==0].rejection_count_11_nonsaturated_conditions.mean(),'normal_ever_rejected_nontrivial':int((vn.rejection_count_11_nonsaturated_conditions>0).sum()),'baseline_score_vs_vulnerability_normal_spearman':stats.spearmanr(vn.baseline_score,vn.rejection_count_11_nonsaturated_conditions).statistic,'defective_always_rejected':int(qwide.loc[test.index[y==1]].all(axis=1).sum()),'defective_score_instability_max_abs_delta_median':float(vul[vul.numeric_label==1].max_abs_delta.median()),'max_pairwise_normal_delta_correlation_b06_c115':stats.spearmanr(wide.loc[test.index[ni],'brightness_0.60']-ref[ni],wide.loc[test.index[ni],'contrast_1.15']-ref[ni]).statistic})

# Independent correlations and tests from saved photometric features.
corr=[]
for name,ix in [('pooled',np.arange(len(y))),('normal',ni),('defective',di)]:
    for f in ['mean_intensity','std_intensity','fg_mean_intensity','fg_area_prop','histogram_entropy','bright_pixel_prop_gt200']:
        if f not in feat: continue
        a=feat.loc[test.index[ix],f].to_numpy(); b=ref[ix]
        pr=stats.pearsonr(a,b); sr=stats.spearmanr(a,b)
        corr.append(dict(group=name,feature=f,n=len(ix),pearson_r=pr.statistic,pearson_p=pr.pvalue,spearman_rho=sr.statistic,spearman_p=sr.pvalue))
corr=pd.DataFrame(corr); corr['pearson_p_holm_review_family']=holm(corr.pearson_p); corr['spearman_p_holm_review_family']=holm(corr.spearman_p); table('independent_correlations.csv',corr)
photo=[]
for f in ['mean_intensity','std_intensity','fg_mean_intensity','fg_area_prop','histogram_entropy']:
    if f not in feat: continue
    a=feat.loc[all_df[all_df.numeric_label==0].image_id,f].to_numpy(); b=feat.loc[all_df[all_df.numeric_label==1].image_id,f].to_numpy()
    sp=np.sqrt(((len(a)-1)*a.var(ddof=1)+(len(b)-1)*b.var(ddof=1))/(len(a)+len(b)-2))
    photo.append(dict(feature=f,normal_mean=a.mean(),defective_mean=b.mean(),cohens_d=(a.mean()-b.mean())/sp,welch_p=stats.ttest_ind(a,b,equal_var=False).pvalue))
table('independent_photometric_effects.csv',photo)

# Raw stored maps: compare scalar maxima, concentration and spatial argmax changes.
maps=[]
for path in sorted((E3/'raw_anomaly_maps').glob('*.npz')):
    z=np.load(path); row={'file':str(path.relative_to(P)),'keys':','.join(z.files)}
    for key in z.files:
        a=z[key]
        if a.ndim>=2 and a.size>1 and np.issubdtype(a.dtype,np.number):
            row[key+'_shape']=str(a.shape); row[key+'_max']=float(a.max()); row[key+'_argmax']=str(np.unravel_index(a.argmax(),a.shape)); row[key+'_p99']=float(np.quantile(a,.99))
    if 'raw_patch_orig' in z and 'raw_patch_shifted' in z:
        a=z['raw_patch_orig']; b=z['raw_patch_shifted']; row['patch_rank_spearman']=stats.spearmanr(a.ravel(),b.ravel()).statistic
        row['top1_patch_changed']=bool(a.argmax()!=b.argmax()); row['mean_patch_delta']=float((b-a).mean())
    maps.append(row)
table('stored_map_diagnostics.csv',maps)

# Scientific figures use existing scores only.
fig,axes=plt.subplots(1,2,figsize=(12,4.5))
mr=pd.DataFrame(rows)
axes[0].scatter(mr.auroc,mr.fpr*100,color='#245885'); axes[0].set(xlabel='Image AUROC',ylabel='FPR (%) at frozen threshold',title='Ranking and fixed-threshold behavior')
for c in ['reference_1.00','brightness_0.60','brightness_1.40','contrast_1.30']:
    rr=mr[mr.condition_id==c].iloc[0]; axes[0].annotate(c,(rr.auroc,100*rr.fpr),fontsize=7,xytext=(3,4),textcoords='offset points')
for c,color in [('reference_1.00','#245885'),('brightness_0.60','#b37428'),('brightness_1.40','#9b3440')]:
    axes[1].hist(wide.loc[test.index[ni],c],bins=18,histtype='step',density=True,label=c,color=color)
axes[1].axvline(tau,color='black',ls='--',lw=1); axes[1].set(xlabel='Normal image score',ylabel='Density',title='Same 89 source images'); axes[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(R/'figures/ranking_threshold_review.png',dpi=160); plt.close(fig)
fig,ax=plt.subplots(figsize=(10,5)); vals=qwide.loc[test.index[ni],conditions].astype(int); ax.imshow(vals,aspect='auto',cmap='Greys',vmin=0,vmax=1); ax.set_xticks(range(15),conditions,rotation=65,ha='right',fontsize=8); ax.set(ylabel='Normal source image (89)',title='Repeated false alarms: black = rejected at frozen threshold'); fig.tight_layout(); fig.savefig(R/'figures/normal_rejection_matrix.png',dpi=160); plt.close(fig)
save('analysis_runtime.json',{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':__import__('scipy').__version__,'scope':'Existing predictions and maps only; no fitting or new full-scale inference'})
print(json.dumps({'baseline':baseline,'checks':checks,'uncertainty':uncertainty,'graphs':graphs,'sensitivities':sensitivities},indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)))
