import Phaser from 'phaser';
import { makeTextures } from '../systems/textures.js';

export default class BootScene extends Phaser.Scene {
  constructor() { super('Boot'); }
  create() {
    makeTextures(this);
    this.scene.start('Menu');
  }
}
