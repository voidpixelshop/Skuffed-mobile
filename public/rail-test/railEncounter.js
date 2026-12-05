// Game rules for the planned 3D rail sequence. Rendering and movement cameras
// are driven by events so that cutscene/game transitions can share their pose.
const PARTS=['head','torso','leftArm','rightArm','leftLeg','rightLeg'];
export class RailEncounter {
  constructor({rescued=false,health=100,armor=0,scatter=true}={}) {
    this.rescued=rescued;this.health=health;this.armor=armor;this.scatter=scatter;
    this.phase='hallway';this.choice=null;this.enemies=[];this.events=[];this.serial=0;
    this.priya={present:rescued,armed:false,needsHelp:false};this.supplies={health:false,machinegun:false};
    this.spawn('hallway',12,12);
  }
  emit(type,payload={}){this.events.push({type,...payload});}
  drainEvents(){return this.events.splice(0);}
  spawn(origin,count,distance){
    for(let i=0;i<count;i++)this.enemies.push({id:++this.serial,origin,distance:distance+i*.45,hp:3,parts:Object.fromEntries(PARTS.map(p=>[p,true]))});
    this.emit('wave',{origin,count,distance});
  }
  shoot(id,part='torso',damage=1){
    const z=this.enemies.find(e=>e.id===id);if(!z||!PARTS.includes(part)||!z.parts[part]||damage<=0)return false;
    if(part!=='torso'){z.parts[part]=false;this.emit('dismember',{id,part,origin:z.origin});}
    z.hp-=damage;if(part==='head')z.hp=0;
    this.emit('hit',{id,part});
    if(z.hp<=0){this.enemies=this.enemies.filter(e=>e!==z);this.emit('kill',{id,origin:z.origin});if(!this.enemies.length)this.clearedWave();}
    return true;
  }
  reachPlayer(id){
    const zombie=this.enemies.find(e=>e.id===id);if(!zombie||this.phase==='game_over')return false;
    this.enemies=this.enemies.filter(e=>e!==zombie);
    let damage=15,absorbed=Math.min(this.armor,damage);this.armor-=absorbed;damage-=absorbed;this.health=Math.max(0,this.health-damage);
    this.emit('player_hit',{id,health:this.health,armor:this.armor});
    if(this.health===0){this.phase='game_over';this.enemies=[];this.emit('defeat');}
    else if(!this.enemies.length)this.clearedWave();
    return true;
  }
  clearedWave(){
    if(this.phase==='hallway'){this.phase='travel_overlook';this.emit('move',{to:'overlook'});}
    else if(this.phase==='first_side'){this.phase='turn_around';this.emit('turn',{to:this.choice==='left'?'right':'left'});}
    else if(this.phase==='reverse_side'){this.priya.needsHelp=false;this.phase='travel_supplies';this.emit('move',{to:'supplies'});}
    else if(this.phase==='barrier'){this.phase='travel_terminal';this.emit('move',{to:'terminal'});}
  }
  movementComplete(){
    if(this.phase==='travel_overlook'){this.phase='choose_side';this.emit('choice',{options:['left','right']});return true;}
    if(this.phase==='turn_around'){
      this.phase='reverse_side';this.priya.needsHelp=this.rescued;
      this.spawn(this.choice==='left'?'right':'left',this.rescued?8:10,this.rescued?10:5);
      if(this.rescued)this.emit('priya_needs_help');return true;
    }
    if(this.phase==='travel_supplies'){this.phase='supplies';this.emit('supplies',{health:true,machinegun:this.rescued});return true;}
    if(this.phase==='travel_terminal'){this.phase='terminal';this.emit('terminal_ready');return true;}
    return false;
  }
  choose(side){if(this.phase!=='choose_side'||!['left','right'].includes(side))return false;this.choice=side;this.phase='first_side';this.emit('turn',{to:side});this.spawn(side,8,10);return true;}
  collect(type){
    if(this.phase!=='supplies'||!['health','machinegun'].includes(type)||this.supplies[type])return false;
    if(type==='health'){if(this.health>=100)return false;this.health=Math.min(100,this.health+35);}
    else {if(!this.rescued)return false;this.priya.armed=true;}
    this.supplies[type]=true;this.emit('pickup',{item:type});return true;
  }
  leaveSupplies(){if(this.phase!=='supplies')return false;this.phase='barrier';this.spawn('left',4,9);this.spawn('right',4,9);this.spawn('above',4,11);return true;}
  extractDrive(){if(this.phase!=='terminal')return false;this.phase='drive_extracting';this.emit('hard_drive_grab',{sparks:true,wires:true});return true;}
  extractionComplete(){if(this.phase!=='drive_extracting')return false;this.phase='complete';this.emit('complete');return true;}
}

