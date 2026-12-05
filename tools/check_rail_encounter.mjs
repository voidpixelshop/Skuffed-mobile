import assert from 'node:assert/strict';
import {RailEncounter} from '../src/systems/railEncounter.js';
for(const rescued of [false,true]){
 const run=new RailEncounter({rescued,health:50});assert.equal(run.enemies.length,12);
 const first=run.enemies[0];assert.equal(run.shoot(first.id,'leftArm'),true);assert.equal(first.parts.leftArm,false);assert.equal(run.shoot(first.id,'leftArm'),false);assert.equal(run.shoot(first.id,'head'),true);assert(run.drainEvents().some(e=>e.type==='dismember'&&e.part==='head'));
 const clear=()=>{while(run.enemies.length)run.shoot(run.enemies[0].id,'head');};clear();assert.equal(run.phase,'travel_overlook');assert(run.movementComplete());assert(run.choose('left'));clear();assert.equal(run.phase,'turn_around');run.movementComplete();assert.equal(run.priya.needsHelp,rescued);assert.equal(run.enemies[0].distance,rescued?10:5);clear();run.movementComplete();assert.equal(run.phase,'supplies');assert(run.collect('health'));assert.equal(run.health,85);assert.equal(run.collect('machinegun'),rescued);assert(run.leaveSupplies());assert.deepEqual(new Set(run.enemies.map(e=>e.origin)),new Set(['left','right','above']));clear();assert.equal(run.phase,'travel_terminal');run.movementComplete();assert(run.extractDrive());assert.equal(run.extractDrive(),false);assert(run.extractionComplete());assert.equal(run.phase,'complete');
}
console.log('Rail encounter rules: both Priya branches, wave progression, pickups and limb hits passed.');

