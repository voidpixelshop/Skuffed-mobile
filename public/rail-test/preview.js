import * as THREE from './vendor/three.module.js';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { RailEncounter } from './railEncounter.js';
const canvas=document.querySelector('#game'),status=document.querySelector('#status'),message=document.querySelector('#message'),choice=document.querySelector('#choice'),action=document.querySelector('#action'),loading=document.querySelector('#loading'),cross=document.querySelector('#cross');
const params=new URLSearchParams(location.search),rescued=params.get('priya')!=='0',run=new RailEncounter({rescued,health:75});
const scene=new THREE.Scene();scene.background=new THREE.Color(0x0b1012);scene.fog=new THREE.Fog(0x0b1012,16,58);
const camera=new THREE.PerspectiveCamera(62,1,.08,100);camera.position.set(0,1.6,4);camera.lookAt(0,1,-10);
const renderer=new THREE.WebGLRenderer({canvas,antialias:false,powerPreference:'low-power'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.outputColorSpace=THREE.SRGBColorSpace;
function resize(){renderer.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix()}addEventListener('resize',resize);resize();
scene.add(new THREE.HemisphereLight(0x9bb6c9,0x151310,1.3));const lamp=new THREE.DirectionalLight(0xc2d9f4,1.8);lamp.position.set(3,8,5);scene.add(lamp);
const rock=new THREE.MeshStandardMaterial({color:0x202a29,roughness:1}),floor=new THREE.MeshStandardMaterial({color:0x393a37,roughness:1}),blood=new THREE.MeshStandardMaterial({color:0x6c0808,roughness:.45});
// Reuse the office materials already shipped with the game. Repetition is kept
// modest so this first-person test remains light enough for mobile devices.
const texLoader=new THREE.TextureLoader();
function tiledTexture(path,x,y){const t=texLoader.load(path);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(x,y);return t;}
const wallMaterial=new THREE.MeshStandardMaterial({map:tiledTexture('../assets/textures/wall.jpg',3,2),color:0x66716e,roughness:1});
const floorMaterial=new THREE.MeshStandardMaterial({map:tiledTexture('../assets/textures/floor_west.jpg',3,10),color:0x666a63,roughness:1});
const steel=new THREE.MeshStandardMaterial({color:0x333b3a,metalness:.55,roughness:.7});
const fixture=new THREE.MeshBasicMaterial({color:0xc8d9be});
function box(x,y,z,w,h,d,mat){let o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);o.position.set(x,y,z);scene.add(o);return o}
box(0,-.12,-24,38,.24,74,floor);const hallway=[box(0,-.005,-4,8,.03,22,floorMaterial),box(-4,2,-4,.3,4,22,wallMaterial),box(4,2,-4,.3,4,22,wallMaterial),box(0,4,-4,8,.3,22,rock)];
for(let z=5;z>=-14;z-=4){
  hallway.push(box(-3.83,2,z,.25,4,.25,steel),box(3.83,2,z,.25,4,.25,steel));
  hallway.push(box(0,3.82,z,1.6,.08,.22,fixture));
  const light=new THREE.PointLight(0xb1c9b6,8,9,2);light.position.set(0,3.6,z);scene.add(light);hallway.push(light);
}
// Pipes, supports and hazard markings give the corridor an industrial scale.
const rust=new THREE.MeshStandardMaterial({color:0x654535,metalness:.3,roughness:.85});
const caution=new THREE.MeshStandardMaterial({color:0xb39842,roughness:.9});
for(const x of [-3.45,3.45]){
  const pipe=new THREE.Mesh(new THREE.CylinderGeometry(.09,.09,21,10),rust);
  pipe.rotation.x=Math.PI/2;pipe.position.set(x,3.28,-4);scene.add(pipe);hallway.push(pipe);
  for(let z=4;z>=-12;z-=4)hallway.push(box(x,3.28,z,.3,.3,.09,steel));
}
for(let i=0;i<10;i++){
  const mark=box(-3.35+i*.74,.02,-14,.42,.04,.35,caution);mark.rotation.y=.55;hallway.push(mark);
}
for(let i=0;i<7;i++){
  const fragment=box((i%2?1:-1)*(3.1+(i%3)*.12),.11,-7-i*.9,.24+i*.04,.2,.3,rock);
  fragment.rotation.y=i*.9;hallway.push(fragment);
}
for(let i=0;i<20;i++){let x=(i%2?1:-1)*(8+(i%3)*2),z=-16-Math.floor(i/2)*4,o=box(x,2.4,z,3+(i%3),5,3,rock);o.rotation.y=i*.5;}
for(let i=0;i<12;i++){let o=new THREE.Mesh(new THREE.CircleGeometry(.22+(i%3)*.1,14),blood);o.rotation.x=-Math.PI/2;o.position.set(Math.sin(i*5)*2,.005,-i*2);scene.add(o)}
const gun=new THREE.Group(),gm=new THREE.MeshBasicMaterial({color:0x565f5a});let barrel=new THREE.Mesh(new THREE.BoxGeometry(.15,.13,.8),gm);barrel.position.set(.31,-.29,-.7);gun.add(barrel);let stock=new THREE.Mesh(new THREE.BoxGeometry(.24,.25,.42),gm);stock.position.set(.31,-.37,-.35);gun.add(stock);camera.add(gun);scene.add(camera);
const flash=new THREE.Mesh(new THREE.SphereGeometry(.055,8,6),new THREE.MeshBasicMaterial({color:0xffda75}));flash.position.set(.12,-.12,-1.05);flash.visible=false;gun.add(flash);let flashUntil=0,lastAudio=0;
const fireSound=new Audio('../assets/audio/scatter.mp3'),hitSound=new Audio('../assets/audio/hit_1.mp3');fireSound.volume=.45;hitSound.volume=.5;
function playSound(sound){try{sound.currentTime=0;const played=sound.play();if(played?.catch)played.catch(()=>{});}catch{}}
const loader=new GLTFLoader();
const zombieBuffers=await Promise.all(['zombie.glb','zombie_police.glb','zombie_strong.glb'].map(async file=>{const r=await fetch('./models/'+file);if(!r.ok)throw new Error('Zombie model failed to load: '+file);return r.arrayBuffer()}));
// Low-cost rock meshes from Hybrid Engine soften the cave opening while the
// actual first-person characters remain animated 3D models.
async function addCaveRocks(){
  const assets=await Promise.all(['rock_large.glb','rock_face.glb'].map(name=>loader.loadAsync('./models/'+name)));
  for(let i=0;i<14;i++){
    const obj=assets[i%assets.length].scene.clone(true);obj.updateMatrixWorld(true);
    const bounds=new THREE.Box3().setFromObject(obj),size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3());
    const wrapper=new THREE.Group();obj.position.sub(center);wrapper.add(obj);
    wrapper.scale.setScalar((3.5+(i%3))/Math.max(size.x,size.y,size.z,.001));
    wrapper.position.set((i%2?1:-1)*(5.5+(i%3)) ,1.5,-14-Math.floor(i/2)*4);
    wrapper.rotation.y=i*.71;scene.add(wrapper);
  }
}
await addCaveRocks();
// First-person prop blocking: existing locally sourced models, scaled to fit
// the camera. Final hand grip and attachment positioning still need animation.
async function weaponProp(path,length){const asset=await loader.loadAsync(path),model=asset.scene;model.updateMatrixWorld(true);const bounds=new THREE.Box3().setFromObject(model),size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3()),group=new THREE.Group();model.position.sub(center);group.add(model);const longest=Math.max(size.x,size.y,size.z);group.scale.setScalar(length/Math.max(longest,.001));if(size.x===longest)group.rotation.y=Math.PI/2;else if(size.y===longest)group.rotation.x=Math.PI/2;return group;}
const [weaponPropModel,scatterPropModel]=await Promise.all([weaponProp('./models/machinegun.glb',.7),weaponProp('./models/scatter.glb',.3)]);
barrel.visible=false;stock.visible=false;weaponPropModel.position.set(.12,-.19,-.7);scatterPropModel.position.set(.12,-.27,-.81);gun.add(weaponPropModel,scatterPropModel);
const walkAsset=await loader.loadAsync('./models/zombie_walk.glb');
const walkClip=walkAsset.animations[0]?.clone();
if(walkClip)walkClip.tracks=walkClip.tracks.filter(track=>!track.name.endsWith('Hips.position'));
async function makeZombie(index){const buffer=zombieBuffers[index%zombieBuffers.length];const gltf=await new Promise((resolve,reject)=>loader.parse(buffer.slice(0),'',resolve,reject));let model=gltf.scene;model.updateMatrixWorld(true);const bounds=new THREE.Box3().setFromObject(model),size=new THREE.Vector3();bounds.getSize(size);let scale=1.75/Math.max(size.y,.01);model.scale.setScalar(scale);model.updateMatrixWorld(true);let adjusted=new THREE.Box3().setFromObject(model);model.position.y=-adjusted.min.y;return model;}
const pool=await Promise.all(Array.from({length:12},(_,i)=>makeZombie(i)));const mixers=pool.map(model=>{let mixer=new THREE.AnimationMixer(model);if(walkClip)mixer.clipAction(walkClip).play();return mixer});let rendered=new Map(),last=performance.now(),lastFire=0,moveUntil=0,pending=false,pointer={x:0,y:0},ray=new THREE.Raycaster(),pulse=[],viewYaw=0,transition=null;window.__railTest={run,scene,camera,renderer,rendered,mixers};
function syncWave(){for(const [id,obj] of rendered){scene.remove(obj);rendered.delete(id)};run.enemies.forEach((z,i)=>{let model=pool[i%pool.length];if(i>=pool.length)return;let group=new THREE.Group();group.add(model);let side=z.origin==='left'?-1:z.origin==='right'?1:0,x=side*2.1+(i%4-1.5)*.8,forward=-z.distance;group.position.set(camera.position.x+x*Math.cos(viewYaw)+forward*Math.sin(viewYaw),0,camera.position.z-x*Math.sin(viewYaw)+forward*Math.cos(viewYaw));group.rotation.y=Math.PI+viewYaw;group.userData.enemy=z.id;scene.add(group);rendered.set(z.id,group)});}
function updateUI(){status.textContent=`RAIL SHOOTER TEST · HP ${run.health} · ${run.scatter?'SCATTER MG':'MACHINE GUN'} · ZOMBIES ${run.enemies.length}`;choice.hidden=run.phase!=='choose_side';action.hidden=!['supplies','terminal','drive_extracting','complete','game_over'].includes(run.phase);if(run.phase==='supplies'){message.textContent='Health and Priya’s gun are available here.';action.textContent='COLLECT & CONTINUE'}else if(run.phase==='terminal'){message.textContent='The broken terminal contains a hard drive.';action.textContent='TAKE HARD DRIVE'}else if(run.phase==='drive_extracting'){message.textContent='Rook pulls out the hard drive. Sparks and wires will be animated here.';action.textContent='FINISH'}else if(run.phase==='complete'||run.phase==='game_over'){message.textContent=run.phase==='complete'?'End of the encounter logic test.':'Rook was overrun.';action.textContent='RESTART'}else if(run.phase==='choose_side')message.textContent='Choose a direction.';else if(run.phase==='reverse_side'&&rescued)message.textContent='Priya needs help behind you!';else if(run.enemies.length)message.textContent='Drag to aim. Hold anywhere on the scene to fire.';}
function processEvents(){for(const e of run.drainEvents()){if(e.type==='wave')syncWave();else if(e.type==='move'||e.type==='turn'){const from=camera.position.clone(),to=from.clone(),fromRotation=camera.quaternion.clone(),toRotation=fromRotation.clone();if(e.type==='move')to.add(new THREE.Vector3(-Math.sin(viewYaw)*(e.to==='overlook'?18:4),0,-Math.cos(viewYaw)*(e.to==='overlook'?18:4)));if(e.type==='turn'){viewYaw=run.phase==='turn_around'?viewYaw+Math.PI:(e.to==='left'?Math.PI/2:-Math.PI/2);toRotation.setFromEuler(new THREE.Euler(0,viewYaw,0));}const now=performance.now();transition={from,to,fromRotation,toRotation,start:now};pending=true;moveUntil=now+1100;}else if(e.type==='kill'||e.type==='player_hit'){let obj=rendered.get(e.id);if(obj){scene.remove(obj);rendered.delete(e.id)}}else if(e.type==='defeat'){for(const obj of rendered.values())scene.remove(obj);rendered.clear();message.textContent='Rook was overrun.'}else if(e.type==='dismember'){const obj=rendered.get(e.id);if(obj){for(let i=0;i<8;i++){let dot=new THREE.Mesh(new THREE.SphereGeometry(.04,5,4),blood);dot.position.copy(obj.position).add(new THREE.Vector3((Math.random()-.5)*.5,1+Math.random()*.6,(Math.random()-.5)*.4));scene.add(dot);pulse.push({mesh:dot,life:.5})}}}}updateUI()}
window.__railTest.processEvents=processEvents;
function aimAt(x,y){pointer.x=(x/innerWidth)*2-1;pointer.y=-(y/innerHeight)*2+1;cross.style.left=x+'px';cross.style.top=y+'px'}
function fire(){if(performance.now()-lastFire<115||pending||!run.enemies.length)return;lastFire=performance.now();flashUntil=lastFire+70;flash.visible=true;if(lastFire-lastAudio>250){playSound(fireSound);lastAudio=lastFire;}ray.setFromCamera(pointer,camera);let hits=ray.intersectObjects([...rendered.values()],true);let hit=hits.find(x=>{let o=x.object;while(o&&!o.userData.enemy)o=o.parent;return o});if(!hit)return;let obj=hit.object;while(obj&&!obj.userData.enemy)obj=obj.parent;let part=hit.point.y-obj.position.y>1.45?'head':'torso';playSound(hitSound);run.shoot(obj.userData.enemy,part,run.scatter?2:1);processEvents();}
let held=false;canvas.addEventListener('pointerdown',e=>{held=true;aimAt(e.clientX,e.clientY);canvas.setPointerCapture(e.pointerId);fire()});canvas.addEventListener('pointermove',e=>{if(held)aimAt(e.clientX,e.clientY)});canvas.addEventListener('pointerup',()=>held=false);canvas.addEventListener('pointercancel',()=>held=false);
for(const side of ['left','right'])document.querySelector('#'+side).onclick=()=>{run.choose(side);processEvents()};
action.onclick=()=>{if(run.phase==='supplies'){run.collect('health');if(rescued)run.collect('machinegun');run.leaveSupplies()}else if(run.phase==='terminal')run.extractDrive();else if(run.phase==='drive_extracting')run.extractionComplete();else if(run.phase==='complete'||run.phase==='game_over')location.reload();processEvents()};
function tick(now){let dt=Math.min(.05,(now-last)/1000);last=now;flash.visible=now<flashUntil;gun.rotation.y=THREE.MathUtils.lerp(gun.rotation.y,-pointer.x*.16,Math.min(1,dt*12));gun.rotation.x=THREE.MathUtils.lerp(gun.rotation.x,pointer.y*.12,Math.min(1,dt*12));for(const mixer of mixers)mixer.update(dt);if(held)fire();if(pending&&transition){const t=THREE.MathUtils.clamp((now-transition.start)/1100,0,1),eased=t*t*(3-2*t);camera.position.lerpVectors(transition.from,transition.to,eased);camera.quaternion.slerpQuaternions(transition.fromRotation,transition.toRotation,eased);}if(pending&&now>=moveUntil){pending=false;transition=null;run.movementComplete();processEvents()}for(const e of [...run.enemies]){let obj=rendered.get(e.id);if(!obj)continue;const dx=camera.position.x-obj.position.x,dz=camera.position.z-obj.position.z,d=Math.hypot(dx,dz);if(d<.8){run.reachPlayer(e.id);processEvents();break}if(d>0){obj.rotation.y=Math.atan2(dx,dz);obj.position.x+=dx/d*dt*.55;obj.position.z+=dz/d*dt*.55}}pulse=pulse.filter(p=>{p.life-=dt;if(p.life>0)return true;scene.remove(p.mesh);p.mesh.geometry.dispose();return false});renderer.render(scene,camera);requestAnimationFrame(tick)}
processEvents();loading.hidden=true;requestAnimationFrame(tick);
