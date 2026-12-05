import pathlib,io,time,json,hashlib
import numpy as np,pyarrow.parquet as pq,onnxruntime as ort
from PIL import Image,ImageOps
p=pathlib.Path('work/image_research');opt=ort.SessionOptions();opt.intra_op_num_threads=4;s=ort.InferenceSession(str(p/'resnet50.onnx'),sess_options=opt,providers=['CPUExecutionProvider']);X=[];y=[];split=[];h=[];t=time.time()
for f in sorted(p.glob('acne04-shard*.parquet')):
 for batch in pq.ParquetFile(f).iter_batches(columns=['image','level','split'],batch_size=25):
  for row in batch.to_pylist():
   raw=row['image']['bytes'];h.append(hashlib.sha256(raw).hexdigest());im=Image.open(io.BytesIO(raw)).convert('RGB');im=ImageOps.fit(im,(224,224),method=Image.Resampling.BILINEAR);a=np.asarray(im,dtype=np.float32)/255;a=(a-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32);X.append(s.run(None,{'data':a.transpose(2,0,1)[None].astype('float32')})[0][0]);y.append(row['level']);split.append(row['split'])
   if len(y)%200==0:print('Processed',len(y),'seconds',round(time.time()-t),flush=True)
np.savez_compressed(p/'resnet_acne_features.npz',X=X,y=y,split=split,hashes=h);print('done',len(y),round(time.time()-t),flush=True)
