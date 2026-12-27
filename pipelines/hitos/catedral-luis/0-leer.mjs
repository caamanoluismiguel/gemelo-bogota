import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import draco from 'draco3dgltf';import fs from 'fs';
// Paso 0: deja todos los objetos del modelo en su sitio, en tres archivos que lee 3-piso.py.
//   node 0-leer.mjs modelo.glb carpeta-de-trabajo
const [ENTRADA,SAL]=process.argv.slice(2);fs.mkdirSync(SAL,{recursive:true});
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'draco3d.decoder':await draco.createDecoderModule()});
const d=await io.read(ENTRADA);
const P=[],N=[],I=[],O=[];let v=0,ii=0;
const mats=d.getRoot().listMaterials();
for(const n of d.getRoot().listNodes()){const cam=n.getCamera();const M=n.getWorldMatrix();
 if(cam){O.push({cam:n.getName(),M,yfov:cam.getYFov&&cam.getYFov(),asp:cam.getAspectRatio&&cam.getAspectRatio()});continue;}
 const m=n.getMesh();if(!m)continue;
 // normal matrix = inverse transpose (cofactors)
 const a=M[0],b=M[4],c=M[8],e=M[1],f=M[5],g=M[9],h=M[2],i=M[6],j=M[10];
 const C=[f*j-g*i,g*h-e*j,e*i-f*h,c*i-b*j,a*j-c*h,b*h-a*i,b*g-c*f,c*e-a*g,a*f-b*e];const det=a*C[0]+b*C[1]+c*C[2];
 for(const p of m.listPrimitives()){const pos=p.getAttribute('POSITION'),nor=p.getAttribute('NORMAL'),idx=p.getIndices();const k=pos.getCount();const pp=new Float32Array(k*3),nn=new Float32Array(k*3);const q=[];let lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];
  for(let t=0;t<k;t++){pos.getElement(t,q);const x=a*q[0]+b*q[1]+c*q[2]+M[12],y=e*q[0]+f*q[1]+g*q[2]+M[13],z=h*q[0]+i*q[1]+j*q[2]+M[14];pp[3*t]=x;pp[3*t+1]=y;pp[3*t+2]=z;[x,y,z].forEach((w,s)=>{lo[s]=Math.min(lo[s],w);hi[s]=Math.max(hi[s],w)});
   if(nor){nor.getElement(t,q);let X=C[0]*q[0]+C[1]*q[1]+C[2]*q[2],Y=C[3]*q[0]+C[4]*q[1]+C[5]*q[2],Z=C[6]*q[0]+C[7]*q[1]+C[8]*q[2];const l=Math.hypot(X,Y,Z)||1;const s=det<0?-1:1;nn[3*t]=X/l*s;nn[3*t+1]=Y/l*s;nn[3*t+2]=Z/l*s;}}
  let id=idx?Uint32Array.from(idx.getArray()):Uint32Array.from({length:k},(_, t)=>t);if(det<0)for(let t=0;t<id.length;t+=3){const w=id[t];id[t]=id[t+1];id[t+1]=w;}
  P.push(pp);N.push(nn);I.push(id);O.push({n:n.getName(),m:mats.indexOf(p.getMaterial()),v0:v,nv:k,i0:ii,ni:id.length,lo:lo.map(w=>+w.toFixed(2)),hi:hi.map(w=>+w.toFixed(2)),uv:!!p.getAttribute('TEXCOORD_0')});v+=k;ii+=id.length;}}
const w=(f,L)=>{const h=fs.openSync(f,'w');for(const l of L)fs.writeSync(h,Buffer.from(l.buffer,l.byteOffset,l.byteLength));fs.closeSync(h)};
w(SAL+'/pos.f32',P);w(SAL+'/idx.u32',I);fs.writeFileSync(SAL+'/obj.json',JSON.stringify({mats:mats.map(m=>({n:m.getName(),r:m.getRoughnessFactor(),me:m.getMetallicFactor(),c:m.getBaseColorFactor(),t:!!m.getBaseColorTexture(),ds:m.getDoubleSided(),x:JSON.stringify(m.getExtras())})),O}));
console.log(v,ii/3,O.length);
