import assert from 'node:assert/strict';
import {RailEncounter} from '../src/systems/railEncounter.js';
const r=new RailEncounter({health:20,armor:10});const id=r.enemies[0].id;assert(r.reachPlayer(id));assert.equal(r.armor,0);assert.equal(r.health,15);assert.equal(r.reachPlayer(id),false);assert(r.reachPlayer(r.enemies[0].id));assert.equal(r.health,0);assert.equal(r.phase,'game_over');assert(r.drainEvents().some(e=>e.type==='defeat'));console.log('Approaching zombies spend armor, damage health, and end the encounter at zero.');
