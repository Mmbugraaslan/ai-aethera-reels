// IF YOUR WEBSITE WAS A SHOP - Aethera AI
import * as T from 'three'
import {yurut,onden,yerel,Z,EL,YUMUSAK,Y,el2,serbest,yuru,kis,yum,ka,k3,sin,cos,PI,min,max,abs,kafa,nesneEl,isikIc,isikDis} from 'motor/ortak.js'
import {dukkan,sokak,halka,onay,tabela404,captcha,tepsi,tablet,kese,baget,kurabiye} from './set.js'
let c,r,n,e,s,v,G,S,hal,hal2,ok,t404,cap,tep,tab,kes,ekm,kur,D
const DIS=isikDis({h:.66,hr:'#cfe2ff',hz:'#c79a6c',a:[[-4.6,5.4,6.4],[0,1.2,0],3.1,'#ffe6bd',5.2],b:[[4,3,5],[0,1.2,0],.55,'#cfe2ff']})
const IC=isikIc({h:.86,hr:'#fff4e2',hz:'#c09468',a:[[1.6,3.0,4.0],[-.1,.8,-.6],2.5,'#fff0d6',3.2],b:[[-2.2,2.6,1.6],[0,1.1,-.6],.85,'#ffd9a8'],c:[[0,2.3,.1],2.2,'#ffcf8e']})
const ICY=isikIc({h:1.0,hr:'#fff6ea',hz:'#c79c70',a:[[-1.4,3.0,-2.4],[0,1.0,.6],2.5,'#ffeccb',3.2],b:[[1.8,2.4,2.4],[0,1.2,.2],1.0,'#d8ebff'],c:[[0,2.3,.1],2.2,'#ffcf8e']})
const E0=[-.30,0,-1.12],R0=[.62,0,-1.14],N0=[-.22,0,.42],S0=[.72,0,.52]
const orta=(k,o,dy=0,ile=0,ry=0,rx=0)=>{const a=k.kemikYer('LeftHand'),b=k.kemikYer('RightHand'),q=new T.Euler().setFromQuaternion(k.kok.quaternion,'YXZ').y;o.visible=true;o.position.set((a.x+b.x)/2+sin(q)*ile,(a.y+b.y)/2+dy,(a.z+b.z)/2+cos(q)*ile);o.rotation.set(rx,q+ry,0,'YXZ')}
const levhaT=(y=1.16,x=.20,z=.36)=>({...el2([x,y,z],{av:[-1,0,-.15],pr:[-.1,.75,.6],dir:[.8,-.7,-.1]}),pL:EL.tut,pR:EL.tut})
const tepT=(y=1.14,z=.36)=>({...el2([.115,y,z],{av:[0,1,.05],pr:[-.25,.05,1],dir:[.8,-.7,-.2]}),pL:EL.duz,pR:EL.duz})
const kasaE={...el2([.19,.955,.44],{av:[0,-1,.1],pr:[-.1,-.1,1],dir:[.8,-.2,-.5]}),pL:EL.duz,pR:EL.duz}
const donuk=()=>({...e.taban,kok:E0,yon:4,nefes:0,kirp:0,bak:null,yuz:{...Y.kibar,gulus:.75,cene:.20,acikL:.25,acikR:.25},bas:[2,4,7],...kasaE,elR:{p:[-.24,1.22,.34],gov:0,yg:1,av:[.3,.1,1],pr:[.1,1,.1],dir:[-.8,-.6,0]},pR:EL.ac})
const nTab=(o={})=>({...n.taban,kok:N0,yon:180,...o})
const cant=()=>({})
const planlar=w=>{const P=[],p=(b,o)=>P.push({b,set:'d',...o}),q=(b,o)=>P.push({b,set:'s',...o})
  const yuklen=t=>{const L=[.55,1.35,2.15,2.75,3.35,w[1].b+1.3,w[1].s+.42,w[1].s+.95];S.yukle(i=>kis(t,L[i],L[i]+.32));S.parla(t);hal2.visible=t<L[6]+.05;hal2.position.set(0,3.02,1.15);hal2.userData.don(t)}
  const cemT=(o={})=>({...c.taban,kok:[-.44,0,2.15],yon:14,yuz:Y.notr,...el2([.12,1.13,.33],{av:[-.7,.5,.2],pr:[-.2,.2,1],dir:[.8,-.8,-.1]}),pL:EL.tut,pR:EL.tut,...o})
  const rifS=(o={})=>({...r.taban,kok:[.42,0,2.15],yon:-14,yuz:Y.notr,elL:{p:[.20,1.02,.20],gov:.5,yg:1,av:[-.6,.1,-.8],pr:[-1,.1,.1],dir:[.9,-.4,-.4]},elR:{p:[-.17,1.08,.25],gov:.5,yg:1,av:[.6,.1,-.8],pr:[1,.1,.1],dir:[-.9,-.4,-.3]},pL:EL.duz,pR:EL.duz,...o})
  const tabT=()=>orta(c,tab,.045,.03,PI,-.5)
  // 1 — street: the shop is still loading
  q(0,{kam:u=>({p:[ka(.05,0,yum(u,0,2)),1.50,ka(6.0,5.55,yum(u,0,2))],b:[0,1.86,0],fov:46}),
    cem:u=>Z(u,cemT({konus:1,bak:[-.35,1.1,2.6],bakG:.6}),[.42,{bak:[.42,1.62,2.2],bakG:.8,yuz:{...Y.notr,kasKalkL:.35,kasKalkR:.35}},.35]),
    rifat:u=>Z(u,rifS({bak:[.6,1.7,6],bakG:.6}),[1.1,{bak:[-.44,1.7,2.3],bakG:.6},.4]),ek:(u,t)=>{yuklen(t);tabT()}})
  // 2 — owner, proud
  q(w[1].b-.08,{kam:u=>({p:[ka(.18,.24,yum(u,0,3)),1.60,ka(4.05,3.75,yum(u,0,3))],b:[.26,1.62,2.0],fov:40}),
    cem:u=>Z(u,cemT({bak:[.42,1.62,2.2],bakG:.8})),
    rifat:u=>Z(u,rifS({konus:1,bak:[-.44,1.70,2.3],bakG:.55}),[.9,{bak:[.45,1.62,5.6],bakG:.85,yuz:{...Y.notr,kasKalkL:.5,kasKalkR:.5,kirpL:.25,kirpR:.25,gulus:.12}},.5]),ek:(u,t)=>{yuklen(t);tabT()}})
  q(w[1].s+.12,{kam:u=>({p:[0,1.42,ka(6.5,6.35,yum(u,0,1.6))],b:[0,2.35,0],fov:52,salla:.3*(kis(u,.42,.5)*(1-kis(u,.55,.8))+kis(u,.95,1.05)*(1-kis(u,1.1,1.35)))}),
    cem:u=>Z(u,cemT({bak:[.42,1.62,2.2],bakG:.8}),[.32,{bak:[-.1,3.4,0],bakG:1,yon:60,yuz:{...Y.notr,kasKalkL:.5,kasKalkR:.5}},.42]),
    rifat:u=>Z(u,rifS({bak:[.45,1.62,5.6],bakG:.85})),ek:(u,t)=>{yuklen(t);tabT()}})
  // 3 — order
  p(w[2].b-.35,{isik:IC,kam:u=>({p:[ka(1.92,1.80,yum(u,0,2.6)),1.50,ka(1.62,1.52,yum(u,0,2.6))],b:[-.26,1.26,-.30],fov:50}),
    elif:()=>donuk(),nermin:u=>Z(u,nTab({konus:1,bak:kafa(e),bakG:.8,yuz:Y.kibar,...el2([.17,.96,.33],{av:[0,-1,.1],pr:[-.2,-.1,1]}),pL:EL.dogal,pR:EL.dogal,kok:[-.22,0,.62]}),[-1,{...yuru(u,1.7,.2*(1-yum(u,.2,.45)),0)},0],[-.1,{kok:N0},.5]),
    ek:(u,t)=>{hal.visible=true;hal.position.set(E0[0],1.90,E0[2]+.02);hal.lookAt(1.52,1.7,1.6);hal.userData.don(t)}})
  // 4 — she is frozen
  p(w[2].s+.12,{isik:IC,kam:u=>({p:[ka(-.22,-.24,yum(u,0,2)),1.58,ka(.36,.10,yum(u,0,2))],b:[-.29,1.62,-1.08],fov:43}),elif:()=>donuk(),
    nermin:u=>{const hx=sin((u-.75)*13)*.13*kis(u,.7,.85);return u<.55?null:Z(u,nTab({kok:[-.62,0,-.16],yon:158,bak:null,elR:{p:[-.02,1.05,.30],gov:0,yg:1,av:[0,.2,1],pr:[0,1,.1],dir:[-.7,-.7,0]},pR:EL.ac,yuz:Y.notr}),[.55,{elR:{p:[-.16+hx,1.40,.56]}},.22])},
    ek:(u,t)=>{hal.visible=true;hal.position.set(E0[0],1.885,E0[2]+.02);hal.lookAt(-.24,1.7,.3);hal.userData.don(t)}})
  // 5 — she's loading
  p(w[4].b-.14,{isik:IC,kam:u=>({p:[ka(.30,.36,yum(u,0,1.2)),1.52,ka(.30,.20,yum(u,0,1.2))],b:[.58,1.50,-1.12],fov:40}),
    rifat:u=>Z(u,{...r.taban,kok:R0,yon:-12,yuz:Y.notr,konus:1,bak:[-.22,1.42,.42],bakG:.75,...kasaE},[.62,{bas:[5,0,0]},.2],[.85,{bas:[0,0,0]},.25])})
  // 6 — cookies
  const C1=w[5].b-.42
  p(C1,{isik:ICY,kam:u=>({p:[ka(-.02,.04,yum(u,0,2)),1.62,ka(-1.42,-1.30,yum(u,0,2))],b:[.18,1.33,.5],fov:52}),
    nermin:u=>Z(u,nTab({bak:[-.3,1.6,-1.1],bakG:.7,yuz:Y.notr,...el2([.17,.96,.30],{av:[0,-1,.1],pr:[-.2,-.1,1]}),pL:EL.dogal,pR:EL.dogal}),[.42,{bak:[.40,1.18,.35],bakG:.85,yuz:{...Y.notr,kasKalkL:.6,kasKalkR:.6},govde:[-5,0,0]},.25],[1.1,{bak:[.55,1.72,.45],bakG:.8,yuz:Y.bezgin},.35]),
    selim:u=>{const k=YUMUSAK.cik(kis(u,.06,.50));return Z(u,{...s.taban,kok:[ka(1.75,.60,k),0,ka(.66,.50,k)],yon:ka(-100,-122,k),yuz:Y.kibar,konus:1,bak:[-.22,1.44,.42],bakG:.8,...tepT(1.17,.40)},[-1,{...yuru(u,2.1,.24*(1-kis(u,.4,.55)),0)},0],[.62,{govde:[9,0,0]},.3])},
    ek:()=>{orta(s,tep,.082,.055,-.27*PI)}})
  // 7 — I just want bread
  p(w[6].b-.12,{isik:ICY,kam:u=>({p:[-.30,1.46,ka(-.44,-.38,yum(u,0,1.3))],b:[-.21,1.385,.42],fov:38}),
    nermin:u=>Z(u,nTab({konus:1,bak:[.55,1.72,.40],bakG:.35,yuz:Y.bezgin}),[.25,{bak:[-.22,1.52,-1.0],bakG:.7,yuz:{...Y.notr,kasInL:.35,kasInR:.35,kirpL:.25,kirpR:.25}},.35])})
  // 8 — all or necessary
  p(w[7].b-.10,{isik:ICY,kam:u=>({p:[ka(-.62,-.56,yum(u,0,3)),1.52,ka(-.12,-.08,yum(u,0,3))],b:[.46,1.40,.44],fov:42}),
    selim:u=>Z(u,{...s.taban,kok:[.60,0,.50],yon:-118,yuz:Y.kibar,konus:1,bak:[-.58,1.54,-.10],bakG:.9,...tepT(1.20,.36)},[1.05,{bas:[0,0,9],yuz:{...Y.kibar,kasKalkL:.8,kasKalkR:.8}},.3],[1.55,{bas:[4,0,-4]},.4]),ek:(u,t,o)=>{o.altY=1520;orta(s,tep,.082,.055,0)}})
  // 9 — 404
  p(w[8].b-.32,{isik:IC,kam:u=>({p:[.42,1.50,ka(1.02,.84,yum(u,0,2.2))],b:[.52,1.24,-1.2],fov:46}),
    rifat:u=>Z(u,{...r.taban,kok:R0,yon:-10,yuz:Y.notr,konus:1,bak:[.10,1.45,.6],bakG:.7,...levhaT(.92,.215,.44)},[.10,{...levhaT(1.20,.215,.40)},.24,'geri']),elif:()=>donuk(),
    ek:(u,t,o)=>{o.altY=1478;orta(r,t404,.03,.03);hal.visible=true;hal.position.set(E0[0],1.89,E0[2]);hal.lookAt(.3,1.6,.7);hal.userData.don(t)}})
  // 10 — it is right behind you
  p(w[9].b-.14,{isik:ICY,kam:u=>({p:[.16,1.52,ka(-.86,-.80,yum(u,0,1.3))],b:[-.14,1.36,.42],fov:43}),
    nermin:u=>Z(u,nTab({konus:1,yon:165,bak:[.62,1.5,-1.1],bakG:.7,yuz:{...Y.bezgin,kirpL:.35,kirpR:.35}}),[.12,{elR:{p:[-.20,1.34,.42],gov:0,yg:1,av:[.2,-1,0],pr:[-.25,.18,1],dir:[-.8,-.6,0]},pR:EL.isaret},.28])})
  p(w[9].s+.10,{isik:IC,kam:u=>({p:[.46,1.50,ka(.98,.90,yum(u,0,1.4))],b:[.60,1.42,-1.2],fov:46}),
    rifat:u=>Z(u,{...r.taban,kok:R0,yon:-8,yuz:Y.notr,bak:[.2,1.45,.6],bakG:.7,...levhaT(1.20,.215,.40)},[.12,{yon:30,govde:[0,34,0],bak:[1.7,1.5,-2.2],bakG:1},.42],[.86,{yon:-8,govde:[0,0,0],bak:[.32,1.5,.6],bakG:.8},.38]),ek:()=>orta(r,t404,.03,.03)})
  // 11 — turn it off and on again
  p(w[10].b-.10,{isik:IC,kam:u=>({p:[ka(.40,.44,yum(u,0,2)),1.50,ka(.12,-.02,yum(u,0,2))],b:[.58,1.46,-1.12],fov:43}),
    rifat:u=>Z(u,{...r.taban,kok:R0,yon:-10,yuz:Y.notr,konus:1,bak:[-.05,1.46,.42],bakG:.75,elR:{p:[-.24,1.06,.32],gov:0,yg:1,av:[.2,.2,1],pr:[0,1,.2],dir:[-.8,-.6,0]},pR:EL.isaret,elL:kasaE.elL,pL:EL.duz},[.45,{elR:{p:[-.20,1.24,.40],av:[.4,-.4,.6],pr:[.3,.35,1]},bas:[0,-6,3]},.3],[1.15,{elR:{p:[-.13,1.16,.34],pr:[-.1,.6,-.6],av:[0,.6,1]},bas:[0,5,-3]},.35],[1.8,{bas:[4,0,0]},.25])})
  // 12 — so she does
  const D0=w[10].s+.12,yol=u=>{ // out through the door and back
    const a=kis(u,.0,.62),b=kis(u,1.22,1.95);return u<1.1?k3([.25,0,1.5],[1.0,0,3.25],a):k3([1.0,0,3.25],[.1,0,1.0],b)}
  p(D0,{isik:ICY,kam:u=>({p:[-.62,1.72,-1.35],b:[.50,1.12,1.9],fov:50}),
    nermin:u=>{const Pn=yol(u),don=u<.9;return Z(u,{...n.taban,kok:Pn,yon:don?ka(20,24,kis(u,0,.4)):205,yuz:don?Y.notr:Y.bezgin,bak:don?null:[-.3,1.6,-1.1],...yuru(u,2.6,.27,1)})},
    ek:u=>{G.kapi.rotation.y=-1.35*(yum(u,.10,.38)*(1-yum(u,.78,1.0))+yum(u,1.05,1.3)*(1-yum(u,2.0,2.3)))}})
  // 13 — captcha
  const CP=w[11].b-.22
  p(CP,{isik:ICY,kam:u=>u<1.15?({p:[-.50,1.56,ka(-1.10,-1.04,yum(u,0,1.2))],b:[.42,1.16,.40],fov:47}):({p:[ka(-.44,-.40,yum(u,1.15,2.4)),1.24,ka(-.66,-.61,yum(u,1.15,2.4))],b:[.375,1.07,.31],fov:46}),
    selim:u=>Z(u,{...s.taban,kok:[.64,0,.62],yon:-140,yuz:Y.kibar,konus:1,bak:[-.28,1.5,-.4],bakG:.7,...levhaT(.95,.27,.42)},[.02,{...levhaT(1.10,.27,.40)},.24,'geri']),ek:(u,t,o)=>{o.altY=1545;orta(s,cap,.05,.03)}})
  p(w[12].b-.16,{isik:ICY,kam:u=>({p:[-.22,1.44,ka(-.36,-.30,yum(u,0,1.4))],b:[-.215,1.385,.42],fov:37}),
    nermin:u=>Z(u,nTab({konus:1,bak:[.42,1.15,.10],bakG:.6,yuz:Y.bezgin}),[.42,{bak:[-.22,1.46,-.6],bakG:.9,yuz:{...Y.notr,kirpL:.42,kirpR:.42,kasIcL:.2,kasIcR:.2}},.3])})
  p(w[13].b-.12,{isik:ICY,kam:u=>({p:[-.40,1.62,ka(-.92,-.86,yum(u,0,1.2))],b:[.45,1.27,.45],fov:46}),
    selim:u=>Z(u,{...s.taban,kok:[.64,0,.62],yon:-140,yuz:Y.kibar,konus:1,bak:[-.22,1.45,.3],bakG:.7,...levhaT(1.10,.27,.40)},[.22,{bas:[0,-8,0]},.16],[.42,{bas:[0,8,0]},.18],[.66,{bas:[0,0,0]},.18]),ek:(u,t,o)=>{o.altY=1545;orta(s,cap,.05,.03)}})
  // 14 — nobody buys bread
  const tam=()=>S.yukle(8)
  q(w[14].b-.42,{kam:u=>({p:[ka(-.08,0,yum(u,0,3)),1.52,ka(5.35,5.05,yum(u,0,3))],b:[0,1.56,2.0],fov:43}),
    cem:u=>Z(u,cemT({bak:[.42,1.62,2.3],bakG:.75,yuz:Y.notr}),[2.35,{bak:[-.05,1.55,5.2],bakG:1,yuz:{...Y.notr,kirpL:.3,kirpR:.3}},.35]),
    rifat:u=>Z(u,rifS({konus:1,bak:[.9,1.2,5],bakG:.6,yuz:Y.uzgun,bas:[8,0,0],...serbest(r)}),[1.0,{bas:[3,0,-5],omuz:[10,10]},.4],[1.5,{omuz:[0,0]},.4]),ek:(u,t)=>{yuklen(t);tam();hal2.visible=false;tabT()}})
  q(w[15].b-.12,{kam:u=>({p:[ka(-.30,-.34,yum(u,0,1.4)),1.62,ka(3.45,3.30,yum(u,0,1.4))],b:[-.42,1.60,2.1],fov:38}),
    cem:u=>Z(u,cemT({konus:1,bak:[.42,1.72,2.9],bakG:.75,yuz:{...Y.notr,kasKalkL:.3,kasKalkR:.3}}),[1.05,{bak:[-.40,1.2,2.6],bakG:.6,yuz:{...Y.notr,gulus:.25}},.3]),rifat:u=>Z(u,rifS({yuz:Y.uzgun,bak:[-.44,1.7,2.3],...serbest(r)})),ek:()=>{tam();tabT()}})
  // 15 — tap: everything loads at once
  const TP=w[15].s+.16
  q(TP,{kam:u=>({p:[0,1.40,ka(6.6,5.9,YUMUSAK.cik(kis(u,.35,1.5)))],b:[0,2.42,0],fov:53,salla:.35*kis(u,.5,.56)*(1-kis(u,.65,1.0))}),
    cem:u=>Z(u,cemT({bak:[-.40,1.2,2.6],bakG:.6}),[.08,{elR:{p:[-.02,1.24,.36],av:[0,-.6,-.8],pr:[.2,-.3,1]},pR:EL.isaret},.16],[.30,{elR:{p:[-.02,1.17,.36]}},.08],[.55,{bak:[.05,3.0,0],yon:50,bakG:1},.35]),
    rifat:u=>Z(u,rifS({yuz:Y.uzgun,bak:[-.44,1.4,2.4],...serbest(r)}),[.52,{yuz:Y.sok,bak:[-.05,3.0,0],bakG:1,yon:-70},.35]),
    ek:(u,t,o)=>{S.yukle(i=>u<.38?(1-kis(u,.30,.37)):kis(u,.46+i*.045,.70+i*.045));S.parla(t);tabT();o.beyaz=.30*kis(u,.42,.48)*(1-kis(u,.5,.85))}})
  // 16 — the new shop
  p(w[16].b-.42,{isik:IC,kam:u=>({p:[ka(1.90,1.74,yum(u,0,2.6)),1.50,ka(1.60,1.46,yum(u,0,2.6))],b:[-.24,1.26,-.30],fov:50}),
    elif:(u,t)=>Z(t-w[17].b,{...e.taban,kok:E0,yon:6,yuz:{...Y.kibar,gulus:.8},konus:1,bak:kafa(n),bakG:.7,...kasaE},[-.10,{elR:{p:[-.05,1.13,.62],gov:0,yg:1,av:[.8,.3,.2],pr:[.1,.6,1],dir:[-.8,-.6,0]},pR:EL.tut,govde:[9,0,0]},.13,'cik'],[.75,{govde:[2,0,0]},.3]),
    nermin:(u,t)=>Z(t-w[17].b,nTab({konus:1,bak:kafa(e),bakG:.8,yuz:Y.notr,...el2([.17,.96,.33],{av:[0,-1,.1],pr:[-.2,-.1,1]}),pL:EL.dogal,pR:EL.dogal}),[0,{yuz:{...Y.sok,cene:.10},govde:[-5,0,0]},.12],[.35,{elL:{p:[.10,1.10,.42],av:[-.8,.2,.1],pr:[-.1,.6,1]},pL:EL.tut,govde:[2,0,0]},.3]),
    ek:(u,t)=>{const z=t-w[17].b;if(z>-.10){kes.visible=true;nesneEl(e,kes,'Right',[.0,-.10,.0],.8);kes.rotation.set(0,.3,0)}if(z>.0){ok.visible=true;ok.position.set(E0[0],1.98,E0[2]+.02);ok.lookAt(1.5,1.7,1.6);ok.scale.setScalar(max(.01,YUMUSAK.geri(kis(z,.02,.25))))}}})
  const tutK=(o={})=>nTab({elL:{p:[.02,.86,.27],gov:.3,yg:1,av:[-.8,.2,-.3],pr:[-.6,.5,.5],dir:[.8,-.6,0]},pL:EL.tut,elR:{p:[-.20,.80,.24],gov:.6,yg:1,av:[.6,.6,-.2],pr:[.7,.3,.4],dir:[-.8,-.6,0]},pR:EL.tut,...o}),keseN=()=>{orta(n,kes,-.10,.03,.2);kes.scale.setScalar(.88)}
  p(w[17].s+.20,{isik:ICY,kam:u=>({p:[-.10,1.45,ka(-.46,-.38,yum(u,0,1.8))],b:[-.21,1.35,.42],fov:41}),
    nermin:u=>Z(u,tutK({konus:1,bak:[-.2,1.05,.0],bakG:.7,yuz:Y.notr}),[.25,{bak:[1.4,1.5,.2],bakG:.75,yuz:{...Y.notr,kisikL:.6,kisikR:.6,kasInL:.5,kasKalkR:.8}},.25],[.62,{bak:[-1.8,1.5,.1]},.28],[.98,{bak:[-.3,1.56,-1.1],bakG:.8},.22]),ek:keseN})
  p(w[19].b-.12,{isik:IC,kam:u=>({p:[-.20,1.55,ka(.02,-.06,yum(u,0,1.2))],b:[-.30,1.52,-1.10],fov:38}),
    elif:u=>Z(u,{...e.taban,kok:E0,yon:8,yuz:{...Y.kibar,gulus:.85},konus:1,bak:[-.22,1.42,.42],bakG:.7,...kasaE},[.25,{bas:[0,0,6]},.3])})
  // 17 — cookie?
  const K0=w[20].b-.55
  p(K0,{isik:ICY,kam:u=>({p:[ka(.02,.0,yum(u,0,3)),1.60,ka(-1.36,-1.24,yum(u,0,3))],b:[.09,1.31,.5],fov:52}),
    nermin:(u,t)=>Z(t-w[21].b,tutK({konus:1,bak:[-.3,1.5,-1.1],bakG:.6,yuz:{...Y.kibar}}),[w[20].b-w[21].b-.22,{bak:[.42,1.16,.34],bakG:.8,yuz:Y.notr},.25],[w[20].s-w[21].b+.12,{bak:[.55,1.72,.45],bakG:.75,yuz:{...Y.bezgin,kirpL:.35,kirpR:.35}},.25],[.35,{bak:[.36,1.15,.32],bakG:.8,yuz:{...Y.kibar,gulus:.35},elL:{p:[-.42,1.20,.24],gov:0,av:[0,-1,0],pr:[-1,-.1,.2],dir:[.2,-.8,.4]},pL:EL.cimdik},.4],[.98,{elL:{p:[-.12,1.24,.30],av:[-.3,.2,-1],pr:[-.6,.7,.1]},bak:[-.2,1.36,-.4],yuz:{...Y.kibar,gulus:.85,kasKalkL:.4,kasKalkR:.4}},.35]),
    selim:(u,t)=>{const k=YUMUSAK.cik(kis(u,.05,.50));return Z(t-w[21].b,{...s.taban,kok:[ka(1.75,.60,k),0,ka(.66,.50,k)],yon:ka(-100,-122,k),yuz:Y.kibar,konus:1,bak:[-.22,1.44,.42],bakG:.8,...tepT(1.17,.40),govde:[6,0,0]},[1.0,{yuz:{...Y.kibar,gulus:.9,kasKalkL:.7,kasKalkR:.7}},.3])},
    ek:(u,t)=>{orta(s,tep,.082,.055,-.27*PI);kes.visible=true;nesneEl(n,kes,'Right',[.02,-.10,-.02],.7);kes.scale.setScalar(.88);kes.rotation.set(0,.4,.10);const z=t-w[21].b;if(z>.74){tep.userData.tek.visible=false;kur.visible=true;nesneEl(n,kur,'Left',[0,.01,0],1.15);kur.rotation.set(1.2,.3,0)}}})
  // 18 — the street, selling
  const F0=w[21].s+.30
  q(F0,{kam:u=>({p:[ka(-.12,.02,yum(u,0,4)),1.9,ka(9.9,9.5,yum(u,0,4))],b:[0,3.62,0],fov:54}),
    nermin:u=>{const x=.95-1.15*kis(u,.2,4),z=ka(1.1,2.9,kis(u,.1,2.4));return {...n.taban,kok:[x-.55*kis(u,0,4),0,z],yon:-32,yuz:{...Y.kibar,gulus:.7},bak:null,...yuru(u,1.45,.22,1),elR:{p:[-.13,1.0,.26],gov:.5,yg:1,av:[.6,.5,-.2],pr:[.6,.4,.5]},pR:EL.tut}},
    volkan:u=>({...v.taban,kok:[ka(2.6,1.35,kis(u,0,2.6)),0,ka(2.2,1.2,kis(u,0,2.6))],yon:-128,yuz:Y.kibar,bak:[1.05,1.4,0],...yuru(u,1.6,.25*(1-kis(u,2.4,2.8)),1)}),
    rifat:u=>Z(u,{...r.taban,kok:[-.95,0,1.25],yon:12,yuz:{...Y.notr,gulus:.25},bak:[0,1.5,7],elR:{p:[-.30,1.05,.2]}},[.5,{elR:{p:[-.34,1.72,.16],gov:0,yg:1,av:[0,0,1],pr:[0,1,0],dir:[-1,-.4,0]},pR:EL.ac,yuz:{...Y.kibar,gulus:.8}},.35],...[0,1,2,3].flatMap(i=>[[.95+i*.5,{elR:{p:[-.44,1.68,.16]}},.24],[1.2+i*.5,{elR:{p:[-.28,1.74,.16]}},.24]])),
    ek:(u,t,o)=>{tam();S.kok.add(kes);kes.visible=true;nesneEl(n,kes,'Right',[0,-.08,0],.7);kes.rotation.set(0,.4,0);o.super=[["DON'T MAKE THEM WAIT.",F0+.35,372,68,'500'],['LET THEM BUY.',F0+1.15,474,118,'700']];o.not='3D animation made with code. Voices made with AI.'}})
  // 19 — logo
  const L0=F0+3.55
  q(L0,{kam:()=>({p:[0,1.4,8],b:[0,2.7,0],fov:54}),ek:(u,t,o)=>{tam();o.logo=L0}})
  return P}
export default yurut({planlar,once:()=>{if(!hal)return;D.add(kes);kes.scale.setScalar(1);for(const x of [hal,hal2,ok,t404,cap,tep,tab,kes,kur])x.visible=false;tep.userData.tek.visible=true;G.kapi.rotation.y=0},
  kur(C){({cem:c,rifat:r,nermin:n,elif:e,selim:s,volkan:v}=C.kisi);const d=C.sahne(),st=C.sahne(),g=dukkan(),f=sokak();G=g.userData;S=f.userData;d.add(g);st.add(f);D=d;S.kok=st;d.isikV=IC;st.isikV=DIS
    hal=halka();ok=onay();t404=tabela404();cap=captcha();tep=tepsi();kes=kese();kur=kurabiye(0);d.add(hal,ok,t404,cap,tep,kes,kur);hal2=halka(.36,.052,12);tab=tablet();st.add(hal2,tab);return {d,s:st}}})
