import os,io,json,time,zipfile,pathlib,collections
import numpy as np,onnxruntime as ort
from PIL import Image,ImageOps
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score,classification_report,confusion_matrix,balanced_accuracy_score
p=pathlib.Path('work/image_research');d=np.load(p/'blackhead_features.npz'); files=d['files'];y=d['y']; z=zipfile.ZipFile(p/'acne_type.zip');opts=ort.SessionOptions();opts.intra_op_num_threads=4;s=ort.InferenceSession(str(p/'resnet50.onnx'),sess_options=opts,providers=['CPUExecutionProvider']);X=[];t=time.time()
for f in files:
 im=Image.open(io.BytesIO(z.read(str(f)))).convert('RGB');im=ImageOps.fit(im,(224,224),method=Image.Resampling.BILINEAR);a=np.asarray(im,dtype=np.float32)/255;a=(a-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32);out=s.run(None,{'data':a.transpose(2,0,1)[None].astype('float32')})[0][0];X.append(out)
 if len(X)%50==0:print('Processed',len(X),'/',len(files),'seconds',round(time.time()-t),flush=True)
X=np.array(X);tr,te=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y);clf=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,C=.01,class_weight='balanced',random_state=42));clf.fit(X[tr],y[tr]);pred=clf.predict(X[te]);labels=sorted(set(y));out={'note':'Exploratory comparison on same previously used test split; one image per filename-derived source group, patient separation unverified. ResNet50 ImageNet logits with logistic regression. Not diagnosis or detection.','n':len(y),'train':len(tr),'test':len(te),'accuracy':accuracy_score(y[te],pred),'balanced_accuracy':balanced_accuracy_score(y[te],pred),'labels':labels,'confusion_matrix':confusion_matrix(y[te],pred,labels=labels).tolist(),'class_report':classification_report(y[te],pred,labels=labels,output_dict=True,zero_division=0),'seconds':round(time.time()-t)}; (p/'resnet_blackhead_results.json').write_text(json.dumps(out,indent=2),encoding='utf8');np.savez_compressed(p/'resnet_blackhead_features.npz',X=X,y=y,files=files);print(json.dumps(out,indent=2),flush=True)
