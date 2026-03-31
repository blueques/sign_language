/**
 * Hand Pose Definitions for a 3D Avatar
 *
 * This file maps abstract pose names (from the backend) to specific
 * bone rotations for a 3D model skeleton. The model is assumed to
 * be a standard Ready Player Me avatar.
 *
 * Each pose defines the target Euler rotation (in radians) for
 * the finger bones of the right hand.
 */
import * as THREE from 'three';

const euler = (x, y, z) => new THREE.Euler(
  THREE.MathUtils.degToRad(x),
  THREE.MathUtils.degToRad(y),
  THREE.MathUtils.degToRad(z)
);

export const handPoses = {
  default: { /* Neutral open hand */ },
  flat_hand: {
    RightHandIndex1: euler(0, 0, 0), RightHandIndex2: euler(0, 0, 0), RightHandIndex3: euler(0, 0, 0),
    RightHandMiddle1: euler(0, 0, 0), RightHandMiddle2: euler(0, 0, 0), RightHandMiddle3: euler(0, 0, 0),
    RightHandRing1: euler(0, 0, 0), RightHandRing2: euler(0, 0, 0), RightHandRing3: euler(0, 0, 0),
    RightHandPinky1: euler(0, 0, 0), RightHandPinky2: euler(0, 0, 0), RightHandPinky3: euler(0, 0, 0),
    RightHandThumb1: euler(0, 0, 20), RightHandThumb2: euler(0, 0, 20), RightHandThumb3: euler(0, 0, 20),
  },
  fist: {
    RightHandIndex1: euler(0, 0, 90), RightHandIndex2: euler(0, 0, 90), RightHandIndex3: euler(0, 0, 90),
    RightHandMiddle1: euler(0, 0, 90), RightHandMiddle2: euler(0, 0, 90), RightHandMiddle3: euler(0, 0, 90),
    RightHandRing1: euler(0, 0, 90), RightHandRing2: euler(0, 0, 90), RightHandRing3: euler(0, 0, 90),
    RightHandPinky1: euler(0, 0, 90), RightHandPinky2: euler(0, 0, 90), RightHandPinky3: euler(0, 0, 90),
    RightHandThumb1: euler(0, 20, 20), RightHandThumb2: euler(0, 20, 30), RightHandThumb3: euler(0, 20, 30),
  },
  fist_thumb_up: { // 'A'
    ...handPoses.fist,
    RightHandThumb1: euler(0, 0, -80), RightHandThumb2: euler(0, 0, -20), RightHandThumb3: euler(0, 0, 0),
  },
  b_shape: {
    ...handPoses.flat_hand,
    RightHandThumb1: euler(0, 0, 90), RightHandThumb2: euler(0, 0, 90), RightHandThumb3: euler(0, 0, 90),
  },
  c_shape: {
    RightHandIndex1: euler(0, 0, 45), RightHandIndex2: euler(0, 0, 45), RightHandIndex3: euler(0, 0, 45),
    RightHandMiddle1: euler(0, 0, 45), RightHandMiddle2: euler(0, 0, 45), RightHandMiddle3: euler(0, 0, 45),
    RightHandRing1: euler(0, 0, 45), RightHandRing2: euler(0, 0, 45), RightHandRing3: euler(0, 0, 45),
    RightHandPinky1: euler(0, 0, 45), RightHandPinky2: euler(0, 0, 45), RightHandPinky3: euler(0, 0, 45),
    RightHandThumb1: euler(0, -45, 45), RightHandThumb2: euler(0, -45, 45), RightHandThumb3: euler(0, -45, 45),
  },
  d_shape: { // Pointing
    ...handPoses.fist,
    RightHandIndex1: euler(0, 0, 0), RightHandIndex2: euler(0, 0, 0), RightHandIndex3: euler(0, 0, 0),
  },
  i_shape_point_chest: {
    ...handPoses.fist,
    RightHandPinky1: euler(0, 0, 0), RightHandPinky2: euler(0, 0, 0), RightHandPinky3: euler(0, 0, 0),
  },
  fist_cross_chest: {
    ...handPoses.fist,
  },
  // Add more poses here...
};

export const bodyPoses = {
  default: { Hips: { position: [0, -0.8, 0] }, RightArm: euler(0,0,70), LeftArm: euler(0,0,-70) },
  forward: { RightArm: euler(-45, 0, 70) },
  chin: { RightArm: euler(-100, 30, 90) },
  forehead: { RightArm: euler(-120, 0, 90) },
  side_out: { RightArm: euler(-20, -40, 70) },
  chest: { RightArm: euler(-70, 45, 110) },
};
