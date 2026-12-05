import zipfile,re,collections,random,io,hashlib,json,pathlib,time
import numpy as np, onnxruntime as ort
from PIL import Image,ImageOps
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix,classification_report
p=pathlib.Path('work/image_research');z=zipfile.ZipFile(p/'acne_type.zip'); grouped=collections.defaultdict(list)
for f in z.namelist():
 if not f.lower().endswith(('.jpg','.jpeg','.png')):continue
 a=f.split('/'); name=re.sub(r'\.rf\.[a-z0-9]+(?=\.)','',a[-1],flags=re.I).lower();name=re.sub(r'[^a-z0-9]','',name);grouped[(a[-2],name)].append(f)
items=[(label,group,sorted(files)[0]) for (label,group),files in sorted(grouped.items())]; sess=ort.InferenceSession(str(p/'mobilenetv2.onnx'),providers=['CPUExecutionProvider']); X=[];y=[];hashes=[]; files=[];st=time.time()
for label,group,f in items:
 data=z.read(f);hashes.append(hashlib.sha256(data).hexdigest()); im=Image.open(io.BytesIO(data)).convert('RGB');im=ImageOps.fit(im,(224,224),method=Image.Resampling.BILINEAR);a=np.asarray(im,dtype=np.float32)/255;a=(a-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32);X.append(sess.run(None,{'data':a.transpose(2,0,1)[None].astype('float32')})[0][0]);y.append(label);files.append(f)
 if len(y)%50==0:print('Processed',len(y),'of',len(items),flush=True)
X=np.array(X);y=np.array(y);hashes=np.array(hashes); ids=np.arange(len(y));tr,te=train_test_split(ids,test_size=.3,random_state=42,stratify=y);shared=set(hashes[tr]);te=np.array([i for i in te if hashes[i] not in shared]);m=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,C=.01,class_weight='balanced',random_state=42));m.fit(X[tr],y[tr]);pred=m.predict(X[te]);classes=sorted(set(y)); report=classification_report(y[te],pred,labels=classes,output_dict=True,zero_division=0);out={'details':'one representative per filename-derived source group; stratified 70/30 split; exact byte hashes shared with train removed from test; no independent patient IDs; classification not detection','n_representatives':len(y),'train':len(tr),'test':len(te),'label_counts':dict(collections.Counter(y)),'classes':classes,'accuracy':accuracy_score(y[te],pred),'balanced_accuracy':balanced_accuracy_score(y[te],pred),'majority_baseline':float(max(collections.Counter(y[tr]).values())/len(tr)),'test_majority_accuracy':float(np.mean(y[te]==collections.Counter(y[tr]).most_common(1)[0][0])),'confusion_matrix':confusion_matrix(y[te],pred,labels=classes).tolist(),'report':report}; (p/'blackhead_results.json').write_text(json.dumps(out,indent=2),encoding='utf8');np.savez_compressed(p/'blackhead_features.npz',X=X,y=y,files=files);print(json.dumps(out,indent=2),flush=True)
