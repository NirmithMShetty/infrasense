/* InfraSense dashboard: modelling kit and the nine animated sector scenes.
   Every scene is built on a plate of radius 24, +z faces the viewer, and returns update(t in seconds). */
function makeScenes(T) {
const MC={},mat=c=>MC[c]||(MC[c]=new T.MeshLambertMaterial({color:c}));
const put=(g,c,x,y,z,sh=true)=>{const m=new T.Mesh(g,typeof c==='string'?mat(c):c);m.position.set(x,y,z);m.castShadow=sh;m.receiveShadow=true;return m};
const box=(w,h,d,c,x=0,y=0,z=0,sh)=>put(new T.BoxGeometry(w,h,d),c,x,y+h/2,z,sh);
const cyl=(a,b,h,c,x=0,y=0,z=0,n=12,sh)=>put(new T.CylinderGeometry(a,b,h,n),c,x,y+h/2,z,sh);
const ball=(r,c,x=0,y=0,z=0,sh)=>put(new T.SphereGeometry(r,10,8),c,x,y,z,sh);
const grp=(x=0,y=0,z=0,...k)=>{const g=new T.Group();g.position.set(x,y,z);if(k.length)g.add(...k);return g};
const SKIN=['#8d5a3b','#a46a45','#7a4a30'];let pc=0;
function person({shirt='#d3261a',pants='#26343a',s=1,bag,hat,skirt}={}){
  const sk=SKIN[pc++%3],g=grp();
  const limb=(x,y,l,w,c,hand)=>{const p=grp(x,y,0,box(w,l,w,c,0,-l,0));if(hand)p.add(box(w,w,w,sk,0,-l-w*.6,0));g.add(p);return p};
  const L=limb(-.5,2.8,2.8,.75,pants),Q=limb(.5,2.8,2.8,.75,pants),A=limb(-1.25,5.3,1.9,.6,shirt,1),B=limb(1.25,5.3,1.9,.6,shirt,1);
  g.add(box(1.9,2.8,1.15,shirt,0,2.7,0),ball(.95,sk,0,6.4,0),put(new T.SphereGeometry(1.04,10,6,0,6.3,0,1.5),hat||'#1c1512',0,6.5,-.08));
  if(hat)g.add(cyl(1.6,1.6,.18,hat,0,6.75,0));
  if(skirt)g.add(cyl(.95,1.55,2.4,skirt,0,.5,0));
  if(bag)g.add(box(1.6,2,.9,bag,0,3.2,-1));
  g.scale.setScalar(s);
  return{g,A,B,walk(t,k=1){const a=Math.sin(t*8)*.6*k;L.rotation.x=a;Q.rotation.x=-a;A.rotation.x=-a*.8;B.rotation.x=a*.8;g.position.y=Math.abs(Math.cos(t*8))*.22*k}};
}
// Moves an object along a polyline; u runs 0..1. Open routes grow in and shrink out at the ends.
function route(pts,closed){
  const P=closed?[...pts,pts[0]]:pts,l=P.slice(1).map((p,i)=>Math.hypot(p[0]-P[i][0],p[1]-P[i][1])),sum=l.reduce((a,b)=>a+b);
  return(o,u)=>{u=(u%1+1)%1;let d=u*sum,i=0;while(i<l.length-1&&d>l[i])d-=l[i++];
    const a=P[i],b=P[i+1],k=d/l[i];o.position.x=a[0]+(b[0]-a[0])*k;o.position.z=a[1]+(b[1]-a[1])*k;o.rotation.y=Math.atan2(b[0]-a[0],b[1]-a[1]);
    if(!closed)o.scale.setScalar((o.userData.s||(o.userData.s=o.scale.x))*Math.max(.01,Math.min(1,u*10,(1-u)*10)))};
}
const ring=(o,r,a,dir=1)=>{o.position.x=Math.cos(a)*r;o.position.z=-Math.sin(a)*r;o.rotation.y=a+(dir>0?Math.PI:0)};
const tree=(x,z,s=1)=>{const g=grp(x,0,z,cyl(.4,.5,2.5,'#6b4a2e'),put(new T.ConeGeometry(2.3,4,7),'#3c7d4c',0,4,0),put(new T.ConeGeometry(1.7,3.4,7),'#4c9159',0,6.2,0));g.scale.setScalar(s);return g};
const roof=(w,d,h,c,x,y,z)=>{const s=new T.Shape([new T.Vector2(-d/2,0),new T.Vector2(d/2,0),new T.Vector2(0,h)]),m=put(new T.ExtrudeGeometry(s,{depth:w,bevelEnabled:false}),c,x-w/2,y,z);m.rotation.y=Math.PI/2;return m};
const house=(x,z,c='#f3e6d0',r='#b4513a')=>grp(x,0,z,box(5,4,5,c),roof(6,6,2.6,r,0,4,0),box(1.2,2.4,.2,'#5a3c28',0,0,2.55,false));
const wheel=(x,y,z,r,w=.7)=>{const m=put(new T.CylinderGeometry(r,r,w,12),'#1d2326',0,0,0),h=put(new T.BoxGeometry(w+.1,r*1.2,r*.35),'#d8dde0',0,0,0,false);m.rotation.z=Math.PI/2;return grp(x,y,z,m,h)};
const car=(c,len=6,h=2.2,top='#dfeaf0')=>{const g=grp(0,0,0,box(3,h,len,c,0,.7,0),box(2.6,1.5,len*.55,top,0,.7+h,-len*.06));for(const x of[-1.5,1.5])for(const z of[-len*.3,len*.3])g.add(wheel(x,.8,z,.8,.5));return g};
const bus=c=>{const g=grp(0,0,0,box(3.4,4,10,c,0,.8,0),box(3.5,1.3,8.6,'#24383f',0,2.6,0,false));for(const x of[-1.6,1.6])for(const z of[-3,3])g.add(wheel(x,.9,z,.9,.5));return g};

const plates=['#b98a4e','#cfe0b8','#e4ecee','#c3c9ca','#a9c08d','#d5dfe4','#dccfb6','#9cc285','#dcd1a9'];
const build=[
function agriculture(g){ // farmer hoeing, tractor ploughing, woman carrying the harvest, crops swaying
  for(let i=-4;i<=4;i++)g.add(box(2*Math.sqrt(500-(i*4.6)**2)*.96,.35,1.5,'#8d6233',0,0,i*4.6,false));
  const pos=[];
  for(let i=-4;i<=4;i++){if(i===1)continue;for(let x=-20;x<=20;x+=2)if(x*x+(i*4.6)**2<440&&!(x>4&&i<-1))pos.push([x,i*4.6])}
  const geo=new T.ConeGeometry(.75,3.6,5);geo.translate(0,1.8,0);
  const ear=new T.SphereGeometry(.5,6,5);ear.translate(0,3.6,0);
  const crop=new T.InstancedMesh(geo,mat('#4f9a3d'),pos.length),ears=new T.InstancedMesh(ear,mat('#f0c63c'),pos.length);crop.castShadow=true;
  g.add(crop,ears,house(13,-13.5,'#f0dcb8','#a84a30'));
  const f=person({shirt:'#f4f1e6',pants:'#f4f1e6',hat:'#e0b656',s:1.25}),hoe=grp(0,-2.2,0,cyl(.14,.14,5.4,'#6b4a2e',0,-2.4,0,6),box(1.3,.25,1,'#7d8a90',0,-2.6,.4));
  hoe.rotation.x=-1.35;f.B.add(hoe);g.add(f.g);
  const w=person({shirt:'#c43a6b',skirt:'#e08a2c',s:1.15});w.g.add(cyl(1.5,1,1.2,'#c99b52',0,7.5,0));g.add(w.g);
  const tr=grp(0,0,0,box(2.6,2.2,5.4,'#d3261a',0,1.6,.8),box(2.9,.3,3,'#24383f',0,6.2,-1.4),cyl(.2,.2,2.2,'#24383f',.8,3.8,2.4,6),box(5,.5,.8,'#7d8a90',0,.6,-4.4));
  for(const x of[-1.2,1.2])for(const z of[-2.6,-.2])tr.add(box(.2,2.6,.2,'#24383f',x,3.7,z));
  const tw=[wheel(-1.9,1.9,-1.2,1.9,1),wheel(1.9,1.9,-1.2,1.9,1),wheel(-1.6,1.1,2.8,1.1),wheel(1.6,1.1,2.8,1.1)],dr=person({shirt:'#2d6fa8',s:.6});
  dr.g.position.set(0,2,-1.4);tr.add(...tw,dr.g);g.add(tr);
  const tp=route([[-19,4.6],[19,4.6]]),wp=route([[-15,-11.5],[3,-11.5],[3,-7],[-15,-7]],1),m=new T.Object3D();
  return t=>{
    pos.forEach((p,i)=>{m.position.set(p[0],.3,p[1]);m.rotation.set(Math.sin(t*1.7+p[0]*.3)*.1,0,Math.sin(t*1.7+p[0]*.25+p[1]*.1)*.16);m.updateMatrix();crop.setMatrixAt(i,m.matrix);ears.setMatrixAt(i,m.matrix)});
    crop.instanceMatrix.needsUpdate=ears.instanceMatrix.needsUpdate=true;
    tp(tr,t*.07);tw.forEach(q=>q.rotation.x=t*3);
    w.walk(t*.8);wp(w.g,t*.035);w.A.rotation.x=w.B.rotation.x=-2.7;
    const a=(Math.sin(t*3)+1)/2;f.g.position.set(-9+Math.floor(t/4.2%5)*3.4,0,14.2);f.g.rotation.y=.5;f.A.rotation.x=f.B.rotation.x=-.7-a*1.5;f.g.rotation.x=(1-a)*.22};
},
function education(g){ // students walking and cycling to college, a graduate waving, two younger children playing ball
  g.add(box(30,9,8,'#f2d791',0,0,-13),roof(32,10,3.6,'#b4412f',0,9,-13),box(13,1,5,'#e4ddca',0,0,-7),box(13,1.4,4.6,'#f8e8bd',0,9,-7.2),roof(14,5.4,3.2,'#b4412f',0,10.4,-7.2),box(3.4,6,.3,'#5a3c28',0,1,-8.8,false),box(6,.1,26,'#e9dcc0',0,0,8,false));
  for(const x of[-5.4,-2.7,2.7,5.4])g.add(cyl(.5,.6,8,'#ffffff',x,1,-5.4,10));
  for(const x of[-12.6,-9,9,12.6])for(const y of[1.6,5.4])g.add(box(2,2.3,.2,'#4f8fa8',x,y,-8.9,false));
  const c=document.createElement('canvas');c.width=1024;c.height=128;const q=c.getContext('2d');q.fillStyle='#1c4a7a';q.fillRect(0,0,1024,128);q.fillStyle='#ffffff';q.font='700 84px "Noto Sans Kannada",sans-serif';q.textAlign='center';q.textBaseline='middle';q.fillText('COLLEGE  ಕಾಲೇಜು',512,70);
  const sg=new T.Mesh(new T.PlaneGeometry(13.6,1.7),new T.MeshBasicMaterial({map:new T.CanvasTexture(c)}));sg.position.set(0,10.1,-4.2);g.add(sg);
  const fl=new T.PlaneGeometry(6,3.7,10,1),fb=fl.attributes.position.array.slice();
  g.add(cyl(.18,.22,17,'#d8dde0',16,0,-2,8),put(fl,new T.MeshLambertMaterial({color:'#e07b22',side:T.DoubleSide}),19,14.9,-2));
  const st=[['#2d6fa8','#d3261a'],['#c43a6b','#27417a',1],['#2d8a5f','#e0a320'],['#e0a320','#8a4aa0',1],['#f4f1e6','#2d6fa8'],['#8a4aa0','#2d8a5f',1]].map(([shirt,bag,sk],i)=>{const p=person({shirt,bag,s:1.2,skirt:sk?shirt:0});if(i%3===0)p.A.add(box(.4,1.5,1.2,'#b4412f',0,-2.4,.3));g.add(p.g);return p});
  const paths=[-1.5,1.5].map(x=>route([[x*5.5,21],[x,14],[x,-7]]));
  const gr=person({shirt:'#1d2733',pants:'#1d2733',skirt:'#1d2733',s:1.3});gr.g.add(box(2.6,.2,2.6,'#1d2733',0,7.4,0),box(.2,1,.2,'#e0a320',1.2,6.5,1.2));gr.A.add(cyl(.28,.28,2,'#ffffff',0,-2.8,0,8));gr.g.position.set(6.6,0,-1.5);gr.g.rotation.y=-.35;g.add(gr.g);
  const rim=z=>{const m=put(new T.TorusGeometry(1.35,.16,6,20),'#1d2326',0,0,0),h=grp(0,1.5,z,m,box(.1,2.5,.1,'#b9c2c6',0,-1.25,0,false),box(.1,.1,2.5,'#b9c2c6',0,0,0,false));m.rotation.y=Math.PI/2;return h};
  const w1=rim(-2),w2=rim(2),cy=person({shirt:'#2d8a5f',bag:'#d3261a',s:.95});cy.g.position.set(0,1.1,-.7);cy.g.rotation.x=.18;
  const bk=grp(0,0,0,w1,w2,box(.25,.25,3.6,'#d3261a',0,2.5,0),box(.25,2,.25,'#d3261a',0,1.6,-.8),box(1,.3,1.3,'#24383f',0,3.5,-.9),box(.25,2.6,.25,'#d3261a',0,1.6,1.9),box(2.2,.2,.2,'#24383f',0,4.2,1.9),cy.g);g.add(bk);
  const bp=route([[-20,11],[20,11]]);
  const b1=person({shirt:'#e07b22',s:.85}),b2=person({shirt:'#2d6fa8',s:.85}),ba=ball(.8,'#d3261a');
  b1.g.position.set(-17.5,0,3);b2.g.position.set(-9.5,0,3);b1.g.rotation.y=Math.PI/2;b2.g.rotation.y=-Math.PI/2;
  g.add(b1.g,b2.g,ba,tree(17,5.5,.9),tree(-19,-5,1),tree(13,15,.8));
  return t=>{
    st.forEach((k,i)=>{k.walk(t*.85+i);paths[i%2](k.g,t*.045+i/6)});
    gr.B.rotation.z=2.5+Math.sin(t*6)*.35;
    bp(bk,t*.085);w1.rotation.x=w2.rotation.x=t*5;cy.walk(t*.6,.9);cy.g.position.y=1.1;cy.A.rotation.x=cy.B.rotation.x=-1.25;
    const p=fl.attributes.position;for(let i=0;i<p.count;i++){const x=fb[i*3]+3;p.setZ(i,Math.sin(t*5-x*1.1)*.13*x)}p.needsUpdate=true;
    const u=t*.55%2,k=u<1?u:2-u;ba.position.set(-16.5+k*6,1+Math.sin(k*Math.PI)*5.5,3);
    b1.A.rotation.x=b1.B.rotation.x=-1.1-(k<.15?.8:0);b2.A.rotation.x=b2.B.rotation.x=-1.1-(k>.85?.8:0)};
},
function healthcare(g){ // ambulance arriving, nurse vaccinating a child, patient walking in
  g.add(box(22,12,9,'#ffffff',0,0,-12),box(22.4,1,9.4,'#2d8a7a',0,12,-12),box(8,.6,5,'#2d8a7a',0,5,-5.5),cyl(.25,.25,5,'#8fa3a8',-3.6,0,-3.4),cyl(.25,.25,5,'#8fa3a8',3.6,0,-3.4),box(4,4.4,.3,'#7fb6c4',0,0,-7.4,false));
  for(const x of[-8.5,-5,5,8.5])for(const y of[2,7])g.add(box(2.2,2.6,.2,'#7fb6c4',x,y,-7.4,false));
  const cr=grp(0,16.5,-12,box(5.4,1.8,1,'#2d9a5f',0,-.9,0),box(1.8,5.4,1,'#2d9a5f',0,-2.7,0));
  g.add(cr,box(40,.12,6.5,'#5d6b70',0,0,12.5,false));
  const am=grp(0,0,0,box(4,4,8,'#ffffff',0,1,-.8),box(3.8,2.6,2.6,'#ffffff',0,1,4.2),box(4.1,.8,8.1,'#2d9a5f',0,2.4,-.8,false),box(3.6,1.2,.2,'#24383f',0,2.3,5.5,false)),aw=[];
  for(const x of[-1.9,1.9])for(const z of[-3,3.4]){const q=wheel(x,1,z,1,.6);aw.push(q);am.add(q)}
  const l1=new T.MeshBasicMaterial({color:'#d3261a'}),l2=new T.MeshBasicMaterial({color:'#2d6fff'});
  am.add(box(1.4,.7,1,l1,-.9,5,2),box(1.4,.7,1,l2,.9,5,2));g.add(am);
  const n=person({shirt:'#ffffff',pants:'#ffffff',skirt:'#ffffff',hat:'#ffffff',s:1.25}),k=person({shirt:'#e0a320',s:.85}),mo=person({shirt:'#8a4aa0',skirt:'#8a4aa0',s:1.2}),p=person({shirt:'#2d6fa8',s:1.2});
  n.g.position.set(8,0,1.5);n.g.rotation.y=Math.PI/2;k.g.position.set(12,0,1.5);k.g.rotation.y=-Math.PI/2;mo.g.position.set(15,0,0);mo.g.rotation.y=-1.3;
  n.B.add(cyl(.16,.16,1.6,'#2d6fa8',0,-3.6,0,6));g.add(n.g,k.g,mo.g,p.g,tree(-17,-6));
  const pp=route([[-17,3],[-4,3],[-1,-1],[0,-6.8]]),ap=route([[-19.5,12.5],[19.5,12.5]]);
  return t=>{
    ap(am,t*.11);aw.forEach(q=>q.rotation.x=t*7);
    const f=Math.sin(t*9)>0,j=Math.max(0,Math.sin(t*1.6));l1.color.set(f?'#ff3020':'#8c2a22');l2.color.set(f?'#2c4a94':'#3f86ff');cr.rotation.y=t*.8;
    n.B.rotation.x=-1.15-j*.5;n.g.position.x=8.3+j*.7;k.g.position.y=Math.max(0,Math.sin(t*1.6-.4))*.25;p.walk(t);pp(p.g,t*.07)};
},
function industry(g){ // gears, stamping press, conveyor, smoke, workers
  g.add(box(28,9,10,'#b9604a',0,0,-12));
  for(let i=0;i<4;i++)g.add(put(new T.ExtrudeGeometry(new T.Shape([new T.Vector2(0,0),new T.Vector2(7,0),new T.Vector2(0,4)]),{depth:10,bevelEnabled:false}),'#5d6b70',-14+i*7,9,-17));
  const ch=[[-9,-15],[-3,-15]];ch.forEach(c=>g.add(cyl(1.1,1.6,21,'#e3d5c8',c[0],0,c[1]),cyl(1.3,1.3,1.4,'#d3261a',c[0],18,c[1])));
  const sm=[...Array(14)].map((_,i)=>{const m=new T.Mesh(new T.SphereGeometry(1.4,8,6),new T.MeshLambertMaterial({color:'#f2f4f4',transparent:true,depthWrite:false}));m.userData.c=ch[i%2];g.add(m);return m});
  const gear=(r,n,c,x,y)=>{const q=grp(x,y,-6.3),d=put(new T.CylinderGeometry(r,r,1,20),c,0,0,0),h=put(new T.CylinderGeometry(r*.3,r*.3,1.3,10),'#24383f',0,0,0);d.rotation.x=h.rotation.x=Math.PI/2;q.add(d,h,box(r*.22,r*.8,1.2,'#24383f',0,0,0,false));
    for(let i=0;i<n;i++){const p=grp(0,0,0,box(r*.34,r*.3,1,c,0,r*.96,0));p.rotation.z=i/n*6.2832;q.add(p)}g.add(q);return q};
  const g1=gear(3.2,12,'#e0a320',-6.5,4.7),g2=gear(2.1,8,'#dfe4e6',-.9,5.2),g3=gear(1.5,6,'#e0a320',2.9,4);
  g.add(box(38,.5,4.6,'#2b3438',0,2.4,5));for(const x of[-17,-8,8,17])g.add(box(.7,2.4,4,'#7d8a90',x,0,5));
  const rl=[];for(let x=-18;x<=18;x+=3){const q=wheel(0,0,0,.7,.3),h=grp(x,2.2,7.4,q);h.rotation.y=Math.PI/2;rl.push(q);g.add(h)}
  const bx=[...Array(6)].map(()=>{const b=grp(0,2.9,5,box(3,2.6,3,'#c9924e'),box(3.05,2.65,.6,'#f1dcae',0,0,0,false));g.add(b);return b});
  g.add(box(1,13,1,'#e0a320',-3.2,0,1.7),box(1,13,1,'#e0a320',3.2,0,1.7),box(7.4,1.6,5,'#e0a320',0,12.4,3.7));
  const pr=grp(0,0,5,box(3.4,1.2,3.4,'#7d8a90'),cyl(.6,.6,6,'#dfe4e6',0,1.2,0));g.add(pr);
  const ws=[[-11,'#2d6fa8'],[11,'#e07b22']].map(([x,c])=>{const w=person({shirt:c,hat:'#f0c63c',s:1.25});w.g.position.set(x,0,11);w.g.rotation.y=Math.PI;g.add(w.g);return w});
  return t=>{
    g1.rotation.z=t;g2.rotation.z=-t*1.5+.2;g3.rotation.z=t*2;
    const s=t*.6,k=s%1,adv=Math.floor(s)+Math.min(1,k/.6),pz=k<.6?0:Math.sin((k-.6)/.4*Math.PI);
    bx.forEach((b,i)=>{const x=(i+adv)%6*6.4-19.2;b.position.x=x;b.scale.setScalar(Math.max(.01,Math.min(1,(x+19.2)/2.5,(19.2-x)/2.5)))});
    pr.position.y=9-pz*3.4;rl.forEach(q=>q.rotation.x=adv*3);
    const a=Math.sin(t*5)*.35;ws[0].A.rotation.x=-1.3+a;ws[0].B.rotation.x=-1.3-a;ws[1].A.rotation.x=ws[1].B.rotation.x=-1.2-pz*.5;
    sm.forEach((m,i)=>{const u=(t*.16+i/14)%1,[x,z]=m.userData.c;m.position.set(x+u*u*9+Math.sin(i*9+t)*.4,21+u*15,z);m.scale.setScalar(.6+u*1.9);m.material.opacity=.85*(1-u)})};
},
function transport(g){ // traffic on a ring road under a moving train
  const rd=put(new T.RingGeometry(14.5,22.5,48),'#4d585c',0,.12,0,false);rd.rotation.x=-Math.PI/2;g.add(rd);
  for(let i=0;i<28;i++){const d=box(.35,.06,1.9,'#f5f5f0',0,.13,0,false);ring(d,18.5,i/28*6.2832);g.add(d)}
  g.add(box(46,1,4.6,'#b9aa94',0,10,0));for(const x of[-11,0,11])g.add(box(1.8,10,3.4,'#d1c4af',x,0,0));for(const z of[-1,1])g.add(box(46,.25,.3,'#5d6b70',0,11,z,false));
  const tr=[...Array(5)].map((_,i)=>{const q=grp(0,11.2,0,box(7,3.8,3,i===4?'#d3261a':'#2d6fa8',0,.5,0),box(6,1.2,3.1,'#eaf3f6',0,2.3,0,false),box(6.4,.5,2.4,'#24383f'));g.add(q);return q});
  const V=[[bus('#d3261a'),16.6,0,1],[car('#e0a320',5,2),16.6,2.1,1],[car('#ffffff'),16.6,4.2,1],[bus('#2d8a5f'),20.5,1,-1],[car('#2d6fa8'),20.5,3,-1],[car('#e0a320',4.4,2.4,'#2d8a5f'),20.5,5,-1]];V.forEach(v=>g.add(v[0]));
  const p=person({shirt:'#8a4aa0',s:1.1}),pr=route([[-11,3.5],[0,10.5],[1,4]],1);g.add(p.g,tree(-7,6),tree(6,-7,1.1),tree(-6,-8,.9),house(6.5,7));
  return t=>{V.forEach(([o,r,a,d])=>ring(o,r,a+t*.28*d,d));
    const u=t*.13%1*86-60;tr.forEach((q,i)=>{const x=u+i*7.5-4,e=Math.min(1,(x+23)/3.5,(23-x)/3.5);q.position.x=x;q.visible=e>.02;q.scale.setScalar(Math.max(.01,e))});
    p.walk(t);pr(p.g,t*.045)};
},
function digital(g){ // tower broadcasting to houses and phones
  const tw=grp(0,0,-4);
  for(const[x,z]of[[-1,-1],[1,-1],[1,1],[-1,1]]){const a=new T.Vector3(x*3.6,0,z*3.6),d=new T.Vector3(x*.5,25,z*.5).sub(a),m=put(new T.CylinderGeometry(.25,.35,d.length(),6),'#d3261a',0,0,0);m.position.copy(a).addScaledVector(d,.5);m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize());tw.add(m)}
  for(let y=4;y<24;y+=4){const w=7.2-y*.25;tw.add(box(w,.35,.35,'#ffffff',0,y,w/2),box(w,.35,.35,'#ffffff',0,y,-w/2),box(.35,.35,w,'#ffffff',w/2,y,0),box(.35,.35,w,'#ffffff',-w/2,y,0))}
  tw.add(cyl(.2,.2,5,'#24383f',0,25,0),ball(.7,'#e0a320',0,30,0));for(const r of[0,2.1,4.2]){const q=grp(0,21,0,box(1,3.4,.5,'#ffffff',0,0,1.6));q.rotation.y=r;tw.add(q)}g.add(tw);
  const H=[[-15,-6],[15,-5],[-13,10],[14,10]];H.forEach((h,i)=>g.add(house(...h,['#f3e6d0','#dcebee','#f5dcc8','#e6e3f2'][i],['#2d6fa8','#b4513a','#2d8a5f','#8a4aa0'][i]),cyl(.12,.12,2,'#24383f',h[0],6,h[1],6)));
  const W=[0,1,2,3].map(()=>{const m=new T.Mesh(new T.TorusGeometry(1,.035,6,40),new T.MeshBasicMaterial({color:'#1577c9',transparent:true,depthWrite:false}));m.rotation.x=Math.PI/2;m.position.set(0,29,-4);g.add(m);return m});
  const pk=new T.MeshBasicMaterial({color:'#1577c9'}),P=[...Array(12)].map((_,i)=>{const m=box(.9,.9,.9,pk,0,0,0,false);m.userData.h=H[i%4];g.add(m);return m});
  const a=person({shirt:'#e07b22',s:1.3}),b=person({shirt:'#2d8a5f',skirt:'#2d8a5f',s:1.25});a.g.position.set(-3,0,13);for(const q of[a,b])q.B.add(box(.7,1.4,.3,'#111111',0,-2.9,.3));g.add(a.g,b.g);
  const bp=route([[4,17],[7,8],[3,6],[1,15]],1);
  return t=>{
    W.forEach((m,i)=>{const u=(t*.35+i/4)%1;m.scale.setScalar(1+u*17);m.material.opacity=1-u});
    P.forEach((m,i)=>{const u=(t*.3+i/4)%1,[x,z]=m.userData.h;m.position.set(x*u,25*(1-u)+7*u+Math.sin(u*Math.PI)*5,-4+(z+4)*u);m.rotation.set(t*2,t*3,0)});
    a.B.rotation.x=-2.5+Math.sin(t*2)*.06;a.A.rotation.x=-.4+Math.sin(t*3)*.4;b.walk(t*.8);bp(b.g,t*.04);b.B.rotation.x=-1.5};
},
function people(g){ // crane and builder, office workers, woman reading
  for(let y=0;y<3;y++){g.add(box(14,.7,9,'#c9c3b8',-9,y*5.4,-10));for(const x of[-15,-9,-3])for(const z of[-13.5,-6.5])g.add(box(.9,4.8,.9,'#9aa3a6',x,y*5.4+.7,z))}
  g.add(box(9,4.6,.5,'#b9604a',-11,.7,-6.4),box(5,4.6,.5,'#b9604a',-12.5,6.1,-6.4),cyl(.9,1.1,26,'#e0a320',5,0,-11,4));
  const ca=box(.14,1,.14,'#24383f',0,0,15,false),ld=box(5,1.2,2,'#b9604a',0,0,15);ca.geometry.translate(0,-.5,0);ca.position.y=0;
  const jb=grp(5,26,-11,box(1.2,1.2,27,'#e0a320',0,0,8),box(2.4,2.6,3,'#5d6b70',0,-1,-6),box(2,2.2,2,'#24383f',0,-1.6,1.6),ca,ld);g.add(jb);
  const h=person({shirt:'#e07b22',hat:'#f0c63c',s:1.25});h.g.position.set(-4,0,0);h.g.rotation.y=-Math.PI/2;h.B.add(box(.3,.3,2.4,'#6b4a2e',0,-2.5,1),box(1,1,1,'#7d8a90',0,-2.8,2.2));
  g.add(h.g,box(3,3.4,3,'#c9924e',-8,0,0),box(42,.1,4.5,'#f0e8d6',0,0,12,false));
  const ws=['#2d6fa8','#8a4aa0','#2d8a5f','#d3261a'].map((c,i)=>{const p=person({shirt:c,skirt:i%2?c:0,s:1.15});p.A.add(box(.5,1.3,1.8,'#6b4a2e',0,-3.2,0));g.add(p.g);return p}),wp=route([[-20,12],[20,12]]);
  const r=person({shirt:'#c43a6b',skirt:'#c43a6b',s:1.25});r.g.position.set(13,0,1);r.g.rotation.y=-.3;r.A.rotation.x=r.B.rotation.x=-1;
  const bl=box(1.3,.15,1.6,'#ffffff',-.65,0,0),br=box(1.3,.15,1.6,'#ffffff',.65,0,0),pg=box(1.2,.06,1.5,'#f4d98a',0,0,0,false);bl.rotation.z=-.25;br.rotation.z=.25;pg.geometry.translate(.6,0,0);
  const bk=grp(0,4.4,2,bl,br,pg);bk.rotation.x=.6;r.g.add(bk);g.add(r.g,tree(18,-5));
  return t=>{jb.rotation.y=-.5+Math.sin(t*.35)*.75;const l=9+Math.sin(t*.7)*6;ca.scale.y=l;ld.position.y=-l-.6;
    h.B.rotation.x=-1.9+Math.abs(Math.sin(t*4))*1.2;ws.forEach((p,i)=>{p.walk(t+i);wp(p.g,t*.045+i/4)});pg.rotation.z=Math.min(1,t*.4%1*2.5)*2.6+.25};
},
function energy(g){ // wind turbines, solar panels, power line lighting a house
  const tb=[[-13,-9,1],[0,-14,1.15],[13,-9,1]].map(([x,z,s])=>{const r=grp(0,20.3,2,ball(.8,'#d3261a'));for(let k=0;k<3;k++){const p=grp(0,0,0,box(1,9,.25,'#ffffff',0,.5,0));p.rotation.z=k*2.0944;r.add(p)}
    const q=grp(x,0,z,cyl(.4,.9,20,'#ffffff'),box(1.3,1.3,3,'#e6ecee',0,19.6,.3),r);q.scale.setScalar(s);g.add(q);return r});
  const sp=[];for(const x of[-14,-8.5,-3])for(const z of[3,9]){const p=grp(x,2.6,z,box(4.8,.3,3.8,'#1d4f86'),box(4.8,.34,.15,'#b9d3e6',0,0,0,false),box(.15,.34,3.8,'#b9d3e6',0,0,0,false));g.add(p,cyl(.25,.25,2.5,'#7d8a90',x,0,z,6));sp.push(p)}
  for(const x of[4,17])g.add(cyl(.3,.4,11,'#6b4a2e',x,0,2,6),box(.4,.4,4,'#6b4a2e',x,9.6,2));for(const z of[.4,3.6])g.add(box(13,.12,.12,'#24383f',10.5,10,z,false));
  const win=new T.MeshBasicMaterial({color:'#f9d648'}),pm=new T.MeshBasicMaterial({color:'#ffcf1f'});g.add(house(12,12),box(1.1,1.3,.2,win,10.4,1.6,14.6,false),box(1.1,1.3,.2,win,13.6,1.6,14.6,false));
  const pl=[0,1,2,3].map(()=>{const m=ball(.5,pm,0,10,0,false);g.add(m);return m}),trs=[tree(20,5,.9),tree(4,9),tree(-19,-2,.9),tree(5,16,.8)];
  const p=person({shirt:'#2d6fa8',hat:'#f0c63c',s:1.15}),pp=route([[-17,14.5],[0,14.5],[0,6],[-17,6]],1);g.add(...trs,p.g);
  return t=>{tb.forEach((r,i)=>r.rotation.z=-t*(1.5+i*.3));sp.forEach(q=>{q.rotation.x=.45;q.rotation.z=Math.sin(t*.25)*.4});
    pl.forEach((m,i)=>m.position.set(4+(t*.5+i/4)%1*13,10,i%2?.4:3.6));trs.forEach((q,i)=>q.rotation.z=Math.sin(t*1.5+i)*.05);p.walk(t);pp(p.g,t*.03)};
},
function amenities(g){ // hand pump, women carrying water, overhead tank, anganwadi children
  for(const x of[-15,-9])for(const z of[-12,-6])g.add(cyl(.5,.5,13,'#c9c3b8',x,0,z,8));
  g.add(cyl(5.4,5.4,6,'#5aa3c9',-12,13,-9,20),put(new T.ConeGeometry(5.8,2.4,20),'#2d6fa8',-12,20.2,-9),cyl(.35,.35,13,'#2d6fa8',-12,0,-9,8));
  const an=house(10,-10,'#f7c9a8','#2d8a5f');an.scale.setScalar(1.7);
  const lv=grp(0,5.4,3,box(.4,.4,7,'#24383f',0,0,-2.2));
  g.add(an,cyl(5,5,.4,'#c9c3b8',0,0,3,20),cyl(.7,.8,5,'#2d8a5f',0,.4,3),box(.6,.6,2.4,'#2d8a5f',0,3.7,4.4),lv,cyl(1.2,.9,1.7,'#d98a3a',0,.4,5.4));
  const wm=new T.MeshBasicMaterial({color:'#3f9be0'}),dr=[...Array(8)].map(()=>{const m=ball(.32,wm,0,0,5.4,false);g.add(m);return m});
  const w=person({shirt:'#c43a6b',skirt:'#c43a6b',s:1.25});w.g.position.set(0,0,-4.4);g.add(w.g);
  const cr=['#e07b22','#2d6fa8','#8a4aa0'].map(c=>{const p=person({shirt:c,skirt:c,s:1.2});p.g.add(ball(1.15,'#d98a3a',0,8.3,0),cyl(.6,.6,.6,'#d98a3a',0,9.1,0));g.add(p.g);return p}),rt=route([[4,8],[16,8],[13,15],[-10,16],[-16,8],[-5,7]],1);
  const k=['#e0a320','#2d8a5f','#d3261a'].map(c=>{const p=person({shirt:c,s:.8});g.add(p.g);return p});g.add(tree(-19,3,.9),tree(20,-2,.9));
  return t=>{const a=Math.sin(t*3);lv.rotation.x=a*.28;w.A.rotation.x=w.B.rotation.x=-1.35+a*.45;w.g.rotation.x=.08+a*.05;
    dr.forEach((m,i)=>{const u=(t*1.1+i/8)%1;m.position.y=3.8-u*u*2.2;m.position.z=5.4+u*.1});
    cr.forEach((p,i)=>{p.walk(t*.8+i);rt(p.g,t*.03+i/3);p.A.rotation.x=-2.8;p.A.rotation.z=.25});
    k.forEach((p,i)=>{const b=t*.9+i*2.09;p.walk(t+i);p.g.position.x=10+Math.cos(b)*3.4;p.g.position.z=1-Math.sin(b)*2.6;p.g.rotation.y=b+Math.PI})};
}];
return build.map((f,i)=>{const b=grp(0,1.2,0),g=grp(0,0,0,cyl(24,24,1.2,plates[i],0,0,0,48),b),up=f(b);up(4+i*3.1);g.traverse(o=>o.userData.sec=i);return{g,up}});
}
