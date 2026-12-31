/* No analytics or persistent state. The sampler is separate from in-app progress. */
(() => {
 'use strict'
 const $=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s))
 const still=()=>matchMedia('(prefers-reduced-motion:reduce)').matches
 const menu=$('#nav-toggle'),nav=$('#global'),soundSwitch=$('.snd')
 function setMenu(on){
   menu.setAttribute('aria-expanded',String(on))
   nav.classList.toggle('open',on)
 }
 menu.addEventListener('click',()=>{const open=!nav.classList.contains('open');setMenu(open);if(open&&menu.matches(':focus-visible'))nav.querySelector('a').focus({preventScroll:true})})
 document.addEventListener('click',e=>{if(!menu.contains(e.target))setMenu(false)})
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){setMenu(false);menu.focus()}})
 document.addEventListener('focusin',e=>{if(!e.target.closest('.mast-inner'))setMenu(false)})
 const soundNames=['peek','tilt','hop','glance','grin','shiver']
 // The game uses 24 kHz, 16-bit mono PCM and a pitch contour for each friend.
 let ctx=null,wantsSound=false,pending=null,current=null,eventID=0
 const samples=new Map()
 function loadVoices(){
  if(!pending)pending=new Promise((resolve,reject)=>{
    const script=document.createElement('script')
    script.src='voices.js';script.async=true
    script.onload=()=>resolve(window.kmCues)
    script.onerror=()=>{pending=null;script.remove();reject(Error('voices unavailable'))}
    document.head.appendChild(script)
  })
  return pending
 }
 function stop(){eventID++;if(current){current.onended=null;try{current.stop();current.disconnect()}catch{}current=null}}
 function toggleAudio(value){
  wantsSound=value
  soundSwitch.setAttribute('aria-checked',String(value))
  soundSwitch.querySelector('b').textContent=value?'ON':'OFF'
  if(!value)stop()
 }
 const showAudioError=()=>{toggleAudio(false);soundSwitch.querySelector('b').textContent='再試行';soundSwitch.setAttribute('aria-label','効果音を再試行')}
 async function cue(key,delay=0,rate=1,end=1){
  if(!wantsSound||document.hidden)return
  stop()
  const t=eventID,start=performance.now()
  try{
   if(!ctx||ctx.state==='closed')ctx=new (window.AudioContext||window.webkitAudioContext)()
   const [voices]=await Promise.all([loadVoices(),ctx.resume()])
   if(!wantsSound||eventID!==t||document.hidden)return
   if(!samples.has(key)){
    const raw=atob(voices[key]),b=ctx.createBuffer(1,raw.length/2,24000),a=b.getChannelData(0)
    for(let j=0;j<a.length;j++)a[j]=((raw.charCodeAt(j*2)|raw.charCodeAt(j*2+1)<<8)<<16>>16)/32768
    samples.set(key,b)
   }
   const buf=samples.get(key),source=ctx.createBufferSource(),v=ctx.createGain()
   const when=ctx.currentTime+Math.max(0,(still()?0:delay)-(performance.now()-start)/1000-Math.min(.1,(ctx.outputLatency||0)+(ctx.baseLatency||0)))
   source.buffer=buf;v.gain.value=.37
   source.playbackRate.setValueAtTime(rate,when)
   if(end!==rate)source.playbackRate.exponentialRampToValueAtTime(end,when+buf.duration*.8/Math.max(rate,end))
   source.connect(v);v.connect(ctx.destination)
   source.onended=()=>{if(current===source)current=null;source.disconnect();v.disconnect()}
   current=source;source.start(when)
  }catch{if(t===eventID)showAudioError()}
 }
 soundSwitch.onclick=()=>{soundSwitch.setAttribute('aria-label','効果音');toggleAudio(!wantsSound);if(wantsSound)cue('peek')}
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
 window.addEventListener('pagehide',stop)
 const steps=[
  ['dew','葉の上の水滴','光を受けた緑の葉に散らばる水滴。',[[68,64],[34,49],[53,32],[22,73],[75,44]],.48,'63%'],
  ['cave','海の洞窟','海底の洞窟で、光が岩の隙間から差し込む。',[[79,60],[82,40],[21,44],[18,72],[34,25]],.41,'59%'],
  ['bamboo','竹林の小道','見上げるほど長い竹の間に小道が続く。',[[30,70],[58,44],[73,54],[23,42],[62,75]], .38,'55%']
 ]
 const area=$('#search-area'),target=$('#missing'),ring=$('#hint-ring'),hint=$('#hint'),next=$('#next'),scene=$('#scene'),message=$('#instruction span'),result=$('#found'),win=$('#hooray'),fly=$('#miss')
 let stage=0,level=0,done=false,missTimer=0,turn=0,foundAt=0,recent=[-1,-1,-1],lastSound='',ready=false
 const cover=$('#paper-cover'),openPhoto=$('#open-photo'),veilPhoto=$('#veil-photo'),skipPhotos=$('#skip-photos')
 const labels=['葉のしずく','海の洞窟','竹林の小道']
 let covered=true,photoShown=false
 function coverPhoto(focus=false){
  covered=true;ready=false;done=false;clearTimeout(missTimer);scene.onload=null;scene.onerror=null
  stop();area.classList.add('veiled');area.classList.remove('show')
  scene.hidden=target.hidden=hint.hidden=next.hidden=ring.hidden=fly.hidden=result.hidden=veilPhoto.hidden=$('#after').hidden=true
  cover.hidden=skipPhotos.hidden=false
  message.textContent=photoShown?'写真を隠しました':'おためしの3枚'
  $('#cover-title').textContent=photoShown?'ひとやすみ。':'どこに、かくれよう？'
  openPhoto.firstChild.nodeValue=labels[stage]+'を見る'
  if(focus)openPhoto.focus({preventScroll:true})
 }
 openPhoto.onclick=e=>{
  e.stopPropagation();const keyboard=openPhoto.matches(':focus-visible')
  present(stage,keyboard)
 }
 veilPhoto.onclick=e=>{e.stopPropagation();coverPhoto(true)}
 const pick=a=>a[Math.floor(Math.random()*a.length)]
 const getPose=()=>{lastSound=pick(soundNames.filter(s=>s!==lastSound));return lastSound}
 const sample=$('.sample'),question=$('#phrasing')
 const resetTitle=()=>{question.src='art/question.svg';question.alt='この子、どこにいる？';sample.innerHTML='<img src="art/plain.svg" width="103" height="100" alt="">'}
 function writeHint(t){
  hint.querySelector('span').textContent=t
  hint.querySelector('svg').style.display=t==='ヒント'?'':'none'
 }
 function present(i,focus=false){
  covered=false;photoShown=true;cover.hidden=skipPhotos.hidden=true
  area.classList.remove('veiled');scene.hidden=true;veilPhoto.hidden=false
  const [name,label,desc,places,density,scale]=steps[i]
  ready=false;stage=i;level=0;done=false;clearTimeout(missTimer)
  area.classList.remove('show')
  let slot=turn===0?0:pick(places.map((_,j)=>j).filter(j=>j!==recent[i]))
  recent[i]=slot
  const [x,y]=places[slot]
  area.style.setProperty('--x',x+'%');area.style.setProperty('--y',y+'%')
  area.style.setProperty('--tilt',[-12,8,5,-5,13][slot]+'deg')
  area.style.setProperty('--density',density);area.style.setProperty('--scale',scale)
  result.hidden=true;$('#after').hidden=true;win.replaceChildren();resetTitle()
  hint.hidden=false;next.hidden=true;target.hidden=true;fly.hidden=true;ring.hidden=true
  $('#count').textContent=i+1
  writeHint('ヒント');message.textContent=label
  scene.alt=desc
  function loaded(){
   if(covered||stage!==i||ready||!scene.complete||!scene.naturalWidth)return
   ready=true;scene.hidden=false;target.hidden=false;hint.disabled=false
   if(focus&&hint.matches(':focus-visible'))hint.focus({preventScroll:true})
   const preload=new Image();preload.src='art/'+steps[(i+1)%3][0]+'.webp'
  }
  scene.onload=loaded
  scene.onerror=()=>{if(!covered&&i===stage){message.textContent='読み込み失敗';hint.disabled=false;writeHint('再読込')}}
  const url='art/'+name+'.webp'
  if(scene.getAttribute('src')!==url||!scene.naturalWidth)scene.src=url
  if(scene.complete&&scene.naturalWidth)loaded()
  if(focus)hint.focus({preventScroll:true})
 }
 function find(){
  if(done||!ready)return
  done=true;foundAt=performance.now();clearTimeout(missTimer)
  const reaction=getPose()
  const keyboard=target.matches(':focus-visible')
  target.hidden=true;hint.hidden=true;fly.hidden=true;ring.hidden=true;next.hidden=false
  message.textContent=stage===2?'3枚とも発見！':'みつけた！'
  next.textContent=stage===2?'葉のしずくへ':labels[stage+1]+'へ'
  $('#after').hidden=stage!==2
  question.alt='あっ、目が合った。';question.src='art/answer.svg'
  sample.innerHTML='<img src="art/awake.svg" alt="" width="103" height="100">'
  $('#cheer').textContent=stage===2?'ぜんぶ、みつけた！':'あっ、目が合った。'
  win.innerHTML=KMdraw.reveal[reaction];result.hidden=false;cue(reaction,.25)
  if(keyboard)next.focus({preventScroll:true})
 }
 target.onclick=e=>{e.stopPropagation();find()}
 area.addEventListener('click',e=>{
  if(done||!ready)return
  const rect=area.getBoundingClientRect(),p=target.getBoundingClientRect()
  const dx=e.clientX-p.left-p.width/2,dy=e.clientY-p.top-p.height/2
  if(Math.hypot(dx,dy)<Math.max(30,p.width*.65)){find();return}
  const x=Math.min(78,Math.max(22,(e.clientX-rect.left)/rect.width*100)),y=Math.min(90,Math.max(13,(e.clientY-rect.top)/rect.height*100))
  fly.style.setProperty('--x',x+'%');fly.style.setProperty('--y',y+'%')
  fly.textContent=Math.hypot(dx,dy)<rect.width*.27?'おしい！':'ここじゃないよ'
  clearTimeout(missTimer);fly.hidden=false
  if(!still()){for(const a of fly.getAnimations?.()||[]){a.currentTime=0}}
  missTimer=setTimeout(()=>fly.hidden=true,925)
 })
 hint.onclick=()=>{
  if(!ready){present(stage);return}
  if(done)return
  level=Math.min(2,level+1);ring.hidden=false
  if(level===1){writeHint('答え');message.textContent='このあたりだよ'}
  else{area.classList.add('show');writeHint('見つけた');message.textContent='ここをタップ！';target.focus({preventScroll:true});hint.hidden=true}
 }
 function advance(focus=true){
  if(!done||performance.now()-foundAt<260)return
  if(stage===2)turn++
  present((stage+1)%3,focus)
 }
 next.onclick=()=>advance()
 $('.closing .btn').addEventListener('click',()=>{turn++;stage=0;$('#count').textContent='1';resetTitle();coverPhoto()})
 let screen=$('#phone-screen')
 const paperSource=screen.getAttribute('src')
 const zoom=$('#large-screen')
 const screenButton=$('#enlarge'),screenPaper=$('#screen-veil'),hideScreen=$('#hide-screen')
 const subject={pool:'深海',disguise:'らせん階段',bridge:'高い吊り橋'}
 const activeMode=()=>$('.switches button[aria-pressed="true"]')
 function previewCover(name){
  const hide=!!name
  const btn=activeMode()
  // A new image cannot retain a previous photo while another mode loads.
  const fresh=new Image(656,1270)
  fresh.id='phone-screen'
  fresh.alt=hide?'':btn.dataset.alt
  fresh.src=hide?paperSource:'art/screen-'+btn.dataset.screen+'.webp'
  screen.replaceWith(fresh);screen=fresh
  screenButton.classList.toggle('shield',hide)
  screenPaper.hidden=!hide
  hideScreen.hidden=hide||!subject[btn.dataset.screen]
  screenButton.setAttribute('aria-label',hide?name+'のゲーム画面を表示':'ゲーム画面を大きく見る')
  if(hide){
   screenPaper.querySelector('b').textContent=name+'の写真'
   screenButton.removeAttribute('aria-haspopup');screen.setAttribute('aria-hidden','true')
  }else{
   screenButton.setAttribute('aria-haspopup','dialog');screen.removeAttribute('aria-hidden')
  }
 }
 hideScreen.onclick=()=>{
  previewCover(subject[activeMode().dataset.screen])
  screenButton.focus({preventScroll:true})
 }
 screenButton.onclick=()=>{
  if(!screenPaper.hidden){previewCover('');return}
  if(!zoom.showModal)return
  const image=screen.cloneNode(false)
  image.removeAttribute('id')
  zoom.querySelector('img').replaceWith(image)
  zoom.showModal()
 }
 zoom.onclose=()=>{
  const image=new Image(656,1270)
  image.src=paperSource;image.alt=''
  zoom.querySelector('img').replaceWith(image)
 }
 zoom.onclick=e=>{if(e.target===zoom)zoom.close()}
 const listen=$('#listen'),hear=$('#hear'),choices=all('.pick'),note=$('#listenMessage')
 let trial=null, tick=0, answered=false
 function pauseQuiz(){
  if(!trial)return
  clearInterval(tick)
  trial.pause()
  choices.forEach(el=>el.classList.remove('current'))
  hear.firstElementChild.textContent='もう一度聴く'
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden)pauseQuiz()})
 window.addEventListener('pagehide',pauseQuiz)
 hear.onclick=async()=>{
  if(trial&&!trial.paused){pauseQuiz();note.textContent='音を止めました。';return}
  stop()
  if(!trial){
   trial=new Audio('art/rain.mp3')
   trial.onended=()=>{
    pauseQuiz()
    choices.forEach(el=>el.disabled=false)
    note.textContent=answered?'時計の音が消えるのは B です。':'時計の音が消えたものを選んでね。'
   }
  }
  try{
   trial.currentTime=0;await trial.play()
   hear.firstElementChild.textContent='停止'
   note.textContent='A・B・C の順に再生中'
   const pulse=()=>choices.forEach((btn,i)=>btn.classList.toggle('current',Math.floor(trial.currentTime/1.48)===i))
   clearInterval(tick);pulse();tick=setInterval(pulse,80)
  }catch{
   pauseQuiz();note.textContent='再生できませんでした。もう一度お試しください。'
  }
 }
 choices.forEach((btn,i)=>btn.onclick=()=>{
  pauseQuiz()
  if(i===1){answered=true;note.textContent='正解！　B だけ、雨の音だね。';choices.forEach(c=>c.classList.remove('current'));btn.classList.add('right')}
  else note.textContent=btn.textContent+' は、時計の音も聞こえるよ。'
 })
 const selectors=all('.switches button')
 selectors.forEach(btn=>btn.onclick=()=>{
  for(const candidate of selectors){
   const active=candidate===btn;candidate.setAttribute('aria-pressed',active)
   document.getElementById(candidate.getAttribute('aria-controls')).hidden=!active
  }
  previewCover(subject[btn.dataset.screen])
  listen.hidden=btn.dataset.screen!=='sounds'
  if(listen.hidden)pauseQuiz()
 })
 const roster=all('.roster button'),actor=$('#perform'),name=$('#friendName')
 let chosen=1
 function perform(id){
  chosen=id;const friend=KMdraw.friends[id]
  for(const btn of roster)btn.setAttribute('aria-pressed',String(Number(btn.dataset.id)===id))
  name.textContent=friend.name;$('#chapter').textContent='第'+(id+1)+'章で仲間になるよ'
  $('#gesture').textContent=friend.act
  actor.setAttribute('aria-label',friend.name+'のしぐさをもう一度見る')
  actor.innerHTML=friend.svg
  KMdraw.play(actor.firstElementChild)
  cue(friend.key,.235,friend.rate,friend.last)
 }
 actor.onclick=()=>perform(chosen)
 roster.forEach(btn=>btn.onclick=()=>perform(Number(btn.dataset.id)))
 document.addEventListener('keydown',e=>{
  if(e.key!=='Escape'||$('dialog[open]'))return
  if(!covered){const here=area.contains(document.activeElement)||hint===document.activeElement||next===document.activeElement;coverPhoto(here)}
  if(!hideScreen.hidden)hideScreen.click()
 })
 previewCover(subject.pool)
 coverPhoto()
})()

