import json,subprocess
L=[ # kim, metin, dosya, b, s, once, extra
('cem',"So, is your website any good?",'tom',.55,2.2,.35),
('rifat',"My website works exactly like my shop.",'axel',.08,3.05,.30),
('nermin',"One loaf of bread, please.",'ann',.08,1.80,2.15),
('nermin',"Hello?",'ann',2.36,2.88,1.6),
('rifat',"She's loading.",'axel',3.5,4.42,.45),
('selim',"Do you accept cookies?",'james',0,1.52,1.0),
('nermin',"I just want bread.",'ann',3.42,4.72,.30),
('selim',"All cookies? Or only the necessary ones?",'james',1.98,4.88,.25),
('rifat',"Error. Bread not found.",'axel',4.92,7.06,.55),
('nermin',"It's right behind you.",'ann',5.15,6.45,.45),
('rifat',"Try going out, and coming back in.",'axel',7.43,9.73,1.55),
('selim',"Select all the pictures with bread.",'james',5.31,7.45,2.65),
('nermin',"They're all bread.",'ann',6.9,8.32,.45),
('selim',"Try again.",'james',7.91,8.8,.40),
('rifat',"Nobody buys bread anymore.",'axel',10.17,12.96,.75),
('cem',"Let me rebuild it.",'tom',2.57,3.83,.55),
('nermin',"One loaf of bread, please.",'ann',8.71,10.1,2.1),
('elif',"Here you go!",'sascha',0,.84,.22),
('nermin',"That's it?",'ann',10.45,11.15,1.0),
('elif',"That's it.",'sascha',1.18,1.75,.30),
('selim',"Cookie?",'james',9.26,9.72,.75),
('nermin',"Oh, go on, then.",'ann',11.67,13.16,.70)]
R=[]
for i,(k,m,f,b,s,o) in enumerate(L):
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'ses/_{f}.mp3','-ss',str(b),'-to',str(s),'-af','afade=t=in:d=0.01','-b:a','192k',f'ses/{i:02d}.mp3'],check=True)
    R.append(dict(kim=k,metin=m,once=o))
F=dict(ad='shop',dosya='aethera_if_your_website_was_a_shop',stil='aethera',altN=12,fps=24,bolum='bolum.js',hiz=1.09,durak=.2,son=6.6,
 karakterler={k:k+'.glb' for k in ('cem','rifat','nermin','elif','selim','volkan')},replikler=R,
 efekt=json.load(open('efekt.json')),muzik=json.load(open('muzik.json')))
json.dump(F,open('film.json','w'),ensure_ascii=False,indent=1)
