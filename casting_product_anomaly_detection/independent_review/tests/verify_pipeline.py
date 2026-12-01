"""Bounded correctness fixtures and existing-checkpoint checks; no training."""
import os, sys, ast, json, hashlib, copy
from pathlib import Path
R=Path(__file__).resolve().parents[1]; P=R.parent
os.environ['MPLCONFIGDIR']=str(R/'logs/matplotlib')
sys.dont_write_bytecode=True
sys.path.insert(0,str(P))
import numpy as np
import pandas as pd
from PIL import Image
import torch
import torch.nn.functional as F
from torchvision import transforms
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.models.patchcore import PatchCore
from src.dataset.dataset import CastingDataset

results={}; failures=[]
def check(name,condition,details=None):
    results[name]={'pass':bool(condition),'details':details}
    if not condition: failures.append(name)
def extract(path,names,env):
    tree=ast.parse(path.read_text(encoding='utf-8'))
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)
    return env
env=extract(P/'scripts/run_exp003_illumination_shift.py',['apply_illumination_shift','ShiftedTestDataset'],{'np':np,'torch':torch,'pd':pd,'Image':Image,'transforms':transforms,'Dataset':torch.utils.data.Dataset})
shift=env['apply_illumination_shift']
x=np.array([0,.1,.4,.5,.9,1],np.float32).reshape(2,3,1).repeat(3,axis=2)
for fam,p in [('brightness',1.4),('brightness',.6),('gamma',.7),('contrast',1.3)]:
    raw=p*x if fam=='brightness' else x**p if fam=='gamma' else x.mean()+p*(x-x.mean())
    out,cl,ch,z,o=shift(x,fam,p)
    check(f'synthetic_{fam}_{p}',np.allclose(out,np.clip(raw,0,1)) and cl==np.mean(raw<0) and ch==np.mean(raw>1),{'clipped_low':cl,'clipped_high':ch})
for fam in ['reference','brightness','gamma','contrast']:
    out,*_=shift(x,fam,1)
    check('identity_array_'+fam,np.array_equal(out,x))
tf=transforms.Compose([transforms.Resize((256,256),interpolation=transforms.InterpolationMode.BILINEAR),transforms.ToTensor(),transforms.Normalize([.485,.456,.406],[.229,.224,.225])])
test=pd.read_csv(P/'data/splits/test.csv'); val=pd.read_csv(P/'data/splits/validation.csv')
sample=pd.concat([val.head(2),test[test.numeric_label==0].head(2),test[test.numeric_label==1].head(2)],ignore_index=True)
inputs=[]; identity=[]
for row in sample.itertuples():
    with Image.open(P/row.relative_path) as im: a=np.array(im.convert('RGB')); direct=tf(im.convert('RGB'))
    for fam in ['reference','brightness','gamma','contrast']:
        b,*_=shift(a.astype(np.float32)/255,fam,1)
        roundtrip=np.round(b*255).astype(np.uint8); actual=tf(Image.fromarray(roundtrip))
        identity.append({'image_id':row.image_id,'family':fam,'pixels_equal':np.array_equal(a,roundtrip),'tensor_equal':torch.equal(direct,actual),'max_tensor_diff':float((direct-actual).abs().max())})
    inputs.append(direct)
pd.DataFrame(identity).to_csv(R/'tables/identity_tensor_checks.csv',index=False)
check('identity_actual_input_tensors',all(z['tensor_equal'] for z in identity),{'images':len(sample),'conditions':4})

# Test the historical coreset method on tiny known fixtures; no image fitting.
dummy=PatchCore.__new__(PatchCore); torch.nn.Module.__init__(dummy)
dummy.device=torch.device('cpu'); dummy.random_seed=42; dummy.dimension_reduction=0
fx=torch.tensor([[0.,0.],[1,0],[4,0],[9,0],[20,0]])
selected=dummy._minimax_greedy_coreset(fx,4)
torch.manual_seed(42); first=int(torch.randint(0,len(fx),(1,)).item()); inds=[first]
for _ in range(3):
    distances=torch.stack([((fx-fx[i])**2).sum(1).sqrt() for i in inds]).min(0).values
    inds.append(int(distances.argmax()))
check('coreset_small_farthest_first',torch.equal(selected,fx[inds]),{'selected_indices':inds})
deg=dummy._minimax_greedy_coreset(torch.ones(5,2),4)
check('coreset_degenerate_duplicate_selection_reproduced',len(torch.unique(deg,dim=0))==1,{'note':'No exclusion mask; duplicate vectors can be selected when all residual distances are zero. Not evidence that historical bank repeats.'})

ck1=torch.load(P/'experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt',map_location='cpu',weights_only=False)
ck2=torch.load(P/'experiments/002_baseline_reproduction/reproduction_b/checkpoints/patchcore_reproB_provenance.pt',map_location='cpu',weights_only=False)
mb1=ck1['memory_bank']; mb2=ck2['memory_bank']; digest=hashlib.sha256(mb1.numpy().tobytes()).hexdigest()
check('checkpoint_banks_exact_equal',torch.equal(mb1,mb2),{'shape':list(mb1.shape),'max_diff':float((mb1-mb2).abs().max()),'sha256':digest,'unique_vectors':len(torch.unique(mb1,dim=0))})
prov=ck2['provenance']; checks={}
for key,path in [('training_split_sha256','data/splits/train.csv'),('dataset_manifest_sha256','data/manifests/dataset_manifest.csv'),('patchcore_source_sha256','src/models/patchcore.py'),('dataset_source_sha256','src/dataset/dataset.py')]:
    checks[key]=prov[key]==hashlib.sha256((P/path).read_bytes()).hexdigest()
check('reproB_provenance_hashes_current',all(checks.values()) and prov['memory_bank_sha256']==digest,checks)

# Guard's actual behavior under memory corruption, using a copied payload only.
from src.utils.provenance import verify_checkpoint_provenance
tampered=dict(ck2); tampered['memory_bank']=mb2.clone(); tampered['memory_bank'][0,0]+=1
guard=verify_checkpoint_provenance(tampered,prov['training_split_sha256'],prov['model_config_sha256'],prov['backbone_architecture'],prov['input_resolution'],prov['feature_layers'])
check('provenance_guard_accepts_tampered_memory_fixture',guard['verified'],{'meaning':'Confirmed coverage gap, not evidence of corruption in saved historical bank'})

cache=Path(torch.hub.get_dir())/'checkpoints/wide_resnet50_2-95faca4d.pth'
if cache.exists():
    check('cached_backbone_file_hash_prefix',hashlib.sha256(cache.read_bytes()).hexdigest().startswith('95faca4d'),{'sha256':hashlib.sha256(cache.read_bytes()).hexdigest(),'caveat':'Matches published filename prefix; original checkpoint did not save a backbone hash'})
    device=torch.device('cuda' if torch.cuda.is_available() else 'cpu'); model=PatchCore(device=device); model.load_checkpoint(str(P/'experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt')); model.eval()
    batch=torch.stack(inputs); before={k:v.clone() for k,v in model.backbone.named_buffers()}
    with torch.no_grad():
        sc,sm=model.predict(batch)
        features,shape=model.extract_patch_features(batch.to(device))
        chunk=features.reshape(-1,1536)[::100][:40]; mem=model.memory_bank
        fast=torch.cdist(chunk,mem).min(1).values
        direct=torch.cdist(chunk.double(),mem.double(),compute_mode='donot_use_mm_for_euclid_dist').min(1).values.float()
        pscore=torch.cdist(features.reshape(-1,1536),mem).min(1).values.reshape(len(sample),-1).max(1).values
    check('backbone_eval_frozen_buffers',not model.backbone.training and all(not p.requires_grad for p in model.backbone.parameters()) and all(torch.equal(v,before[k]) for k,v in model.backbone.named_buffers()),{'batch_images':len(sample)})
    check('feature_grid_shape',list(features.shape)==[6,1024,1536],{'shape':list(features.shape),'spatial':shape})
    check('cdist_vs_float64_direct',float((fast-direct).abs().max())<1e-4,{'queries':len(chunk),'bank_vectors':len(mem),'max_abs_diff':float((fast-direct).abs().max())})
    check('chunking_score_equivalence',float((sc-pscore).abs().max())<1e-3,{'max_abs_diff':float((sc-pscore).abs().max())})
    original=pd.concat([pd.read_csv(P/'experiments/001_patchcore_baseline/validation_scores.csv'),pd.read_csv(P/'experiments/001_patchcore_baseline/predictions.csv')]).set_index('image_id')
    diffs=np.abs(sc.cpu().numpy()-original.loc[sample.image_id,'anomaly_score'].to_numpy())
    check('bounded_saved_checkpoint_inference',float(diffs.max())<1e-3,{'max_abs_diff_5dp_csv':float(diffs.max()),'images':sample.image_id.tolist(),'device':str(device),'note':'Batch shape numerical variation; not full independent reproduction'})
else:
    results['bounded_saved_checkpoint_inference']={'status':'UNABLE TO VERIFY','reason':'No cached weights; no cache download authorized outside review directory'}

R.joinpath('evidence/pipeline_fixture_results.json').write_text(json.dumps({'tests':results,'failed_assertions':failures},indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
if failures: sys.exit(1)
