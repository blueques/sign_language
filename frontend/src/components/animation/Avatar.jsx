/**
 * 3D Avatar Component (More Robust Version)
 */
import { useGLTF } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import { useMemo, useEffect, useState } from 'react';
import * as THREE from 'three';
import { handPoses, bodyPoses } from './poses';

const AVATAR_URL = 'https://models.readyplayer.me/65adfd4554361d774182991e.glb?morphTargets=ARKit,Oculus Visemes';

export default function Avatar({ currentSign, language, speed }) {
  // Add error handling for the GLTF hook
  const { scene, nodes } = useGLTF(AVATAR_URL);
  
  const [targetPose, setTargetPose] = useState({
    hand: handPoses.default || {},
    body: bodyPoses.default || {}
  });

  const skeleton = useMemo(() => {
    if (!scene) return null;
    let skel = null;
    scene.traverse((obj) => {
      if (obj.isSkinnedMesh) skel = obj.skeleton;
    });
    return skel;
  }, [scene]);

  useEffect(() => {
    if (!currentSign) return;

    let newHandPose = handPoses.default || {};
    let newBodyPose = bodyPoses.default || {};

    const signData = currentSign.hand_landmarks?.dominantHand || currentSign.movement?.from?.dominantHand;
    const bodyPosition = signData?.position;

    if (signData?.shape && handPoses[signData.shape]) {
      newHandPose = handPoses[signData.shape];
    }
    
    if (bodyPosition && bodyPoses[bodyPosition]) {
      newBodyPose = { ...(bodyPoses.default || {}), ...bodyPoses[bodyPosition] };
    } else if (currentSign.sign === 'love') {
        newBodyPose = { ...(bodyPoses.default || {}), RightArm: new THREE.Euler(
            THREE.MathUtils.degToRad(-90), 0, THREE.MathUtils.degToRad(110)
        ), LeftArm: new THREE.Euler(
            THREE.MathUtils.degToRad(-90), 0, THREE.MathUtils.degToRad(-110)
        )}
    }
    
    setTargetPose({ hand: newHandPose, body: newBodyPose });
  }, [currentSign]);

  useFrame((state, delta) => {
    if (!skeleton) return;

    const interpolationFactor = Math.min(delta * speed * 10, 1.0);

    // Interpolate hand bones
    if (targetPose.hand) {
      Object.entries(targetPose.hand).forEach(([boneName, targetRotation]) => {
        const bone = skeleton.getBoneByName(boneName);
        if (bone && targetRotation) {
          bone.rotation.slerp(targetRotation, interpolationFactor);
        }
      });
    }
    
    // Interpolate body parts
    if (targetPose.body) {
      Object.entries(targetPose.body).forEach(([boneName, targetTransform]) => {
          const bone = skeleton.getBoneByName(boneName);
          if (bone && targetTransform) {
              if (targetTransform.rotation) {
                  bone.rotation.slerp(targetTransform.rotation, interpolationFactor);
              }
              if (targetTransform.position) {
                  const targetVec = new THREE.Vector3().fromArray(targetTransform.position);
                  bone.position.lerp(targetVec, interpolationFactor);
              }
          }
      });
    }
  });

  return <primitive object={scene} dispose={null} />;
}

useGLTF.preload(AVATAR_URL);
