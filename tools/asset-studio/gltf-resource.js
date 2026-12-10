// Adapted from the project's original loader and disposer.
// https://github.com/Ares-X/LonelySail/blob/649e7c69d4f0ce52ae63217d214a2217cfeed317/src/render/scene/gltf-resource.js
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

export function parseGLTF(bytes, meshoptDecoder = null) {
  return new GLTFLoader().setMeshoptDecoder(meshoptDecoder).parseAsync(bytes, '');
}

export function disposeGltfObject(group) {
  const geometries=new Set(), materials=new Set(), textures=new Set(), images=new Set(), skeletons=new Set();
  group.traverse(node=>{
    if(node.geometry) geometries.add(node.geometry);
    if(node.skeleton) skeletons.add(node.skeleton);
    if(node.material) for(const material of Array.isArray(node.material)?node.material:[node.material])
      materials.add(material);
  });
  for(const skeleton of skeletons) skeleton.dispose();
  for(const geometry of geometries) geometry.dispose();
  for(const material of materials) {
    for(const value of Object.values(material)) if(value?.isTexture) textures.add(value);
    material.dispose();
  }
  for(const texture of textures) {
    if(texture.image?.close) images.add(texture.image);
    texture.dispose();
  }
  for(const image of images) image.close();
}
