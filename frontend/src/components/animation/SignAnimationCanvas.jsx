/**
 * 3D Scene Canvas for the Sign Language Avatar
 */
import { Canvas } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';
import { Suspense } from 'react';
import Avatar from './Avatar';
import LoadingSpinner from '../common/LoadingSpinner';

export default function SignAnimationCanvas({ currentSign, language, speed }) {
  return (
    <div className="sign-avatar">
      <Canvas
        camera={{ position: [0, 0, 1.5], fov: 50 }}
        shadows
        gl={{ preserveDrawingBuffer: true }}
      >
        <ambientLight intensity={0.5} />
        <directionalLight
          position={[3, 3, 5]}
          intensity={1.5}
          castShadow
        />
        <Suspense fallback={null}>
          <group position={[0, -0.8, 0]}>
            <Avatar currentSign={currentSign} language={language} speed={speed} />
          </group>
        </Suspense>
        <OrbitControls
          enableZoom={true}
          enablePan={false}
          minDistance={1}
          maxDistance={3}
          minPolarAngle={Math.PI / 4}
          maxPolarAngle={Math.PI / 1.8}
        />
      </Canvas>
      {/* Fallback for Suspense */}
      <div className="absolute inset-0 flex items-center justify-center -z-10">
          <LoadingSpinner text="Loading 3D model..." />
      </div>
    </div>
  );
}
