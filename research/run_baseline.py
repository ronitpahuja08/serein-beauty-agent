import os,io,time,json,collections, pathlib
import numpy as np, pyarrow.parquet as pq, onnxruntime as ort
from PIL import Image,ImageOps
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix,classification_report
p=pathlib.Path('work/image_research'); paths=sorted(p.glob('acne04-shard*.parquet'))
assert len(paths)==3, paths
session=ort.InferenceSession(str(p/'mobilenetv2.onnx'),sess_options=ort.SessionOptions(),providers=['CPUExecutionProvider'])
features=[];labels=[];splits=[];files=[]; sizes=[]; hashes=[]
import hashlib
start=time.time()
for path in paths:
 tab=pq.read_table(path,columns=['file_name','level','severity','split','image'])
 for row in tab.to_pylist():
  data=row['image']['bytes']; hashes.append(hashlib.sha256(data).hexdigest()); im=Image.open(io.BytesIO(data)).convert('RGB'); sizes.append(im.size)
  im=ImageOps.fit(im,(224,224),method=Image.Resampling.BILINEAR,centering=(.5,.5))
  a=np.asarray(im,dtype=np.float32)/255.; a=(a-np.array([.485,.456,.406],dtype=np.float32))/np.array([.229,.224,.225],dtype=np.float32); a=np.transpose(a,(2,0,1))[None].astype('float32')
  pred=session.run(None,{'data':a})[0][0]; features.append(pred);labels.append(int(row['level']));splits.append(row['split']);files.append(row['file_name'])
  if len(labels)%100==0: print('Processed',len(labels),'seconds',round(time.time()-start),flush=True)
X=np.array(features); y=np.array(labels); s=np.array(splits); train=s=='train'; test=s=='test'; np.savez_compressed(p/'acne_features.npz',X=X,y=y,split=s,files=files)
clf=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,C=.01,random_state=42)); clf.fit(X[train],y[train]); pred=clf.predict(X[test]); classes=sorted(set(y)); majority=collections.Counter(y[train]).most_common(1)[0][0]; md=collections.defaultdict(set)
for h,split in zip(hashes,splits): md[h].add(split)
report={'task':'ACNE04 dataset-specific 4-class severity classification, ImageNet logits + standardized logistic regression; not blackheads or medical diagnosis', 'n':len(y),'train_n':int(train.sum()),'test_n':int(test.sum()),'class_distribution_all':dict(collections.Counter(map(int,y))),'train_distribution':dict(collections.Counter(map(int,y[train]))),'test_distribution':dict(collections.Counter(map(int,y[test]))),'image_sizes_minmax':[list(map(int,np.min(sizes,axis=0))),list(map(int,np.max(sizes,axis=0)))],'exact_duplicate_hashes_cross_split':sum(len(v)>1 for v in md.values()),'accuracy':accuracy_score(y[test],pred),'balanced_accuracy':balanced_accuracy_score(y[test],pred),'majority_class':int(majority),'majority_accuracy':float(np.mean(y[test]==majority)),'confusion_labels':classes,'confusion_matrix':confusion_matrix(y[test],pred,labels=classes).tolist(),'classification_report':classification_report(y[test],pred,labels=classes,output_dict=True,zero_division=0),'elapsed_seconds':round(time.time()-start)}
(p/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2),flush=True)
