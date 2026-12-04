'use client'

import { Suspense, useEffect, useMemo, useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import * as THREE from 'three'
import { cn } from '@/lib/utils'

function CrystalObject() {
  const group = useRef<THREE.Group>(null)
  const wireRef = useRef<THREE.LineSegments>(null)
  const ringRef = useRef<THREE.Mesh>(null)
  const edgeRef = useRef<THREE.LineSegments>(null)
  const goldLightRef = useRef<THREE.PointLight>(null)
  const tealLightRef = useRef<THREE.PointLight>(null)
  const mouse = useRef({ x: 0, y: 0 })

  const geometry = useMemo(() => new THREE.IcosahedronGeometry(1.18, 4), [])
  const edgeGeometry = useMemo(() => new THREE.EdgesGeometry(geometry, 18), [geometry])
  const wireGeometry = useMemo(
    () => new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.55, 2), 12),
    []
  )

  const { particlePositions, particleColors } = useMemo(() => {
    const count = 170
    const positions = new Float32Array(count * 3)
    const colors = new Float32Array(count * 3)
    const gold = new THREE.Color('#f5c542')
    const teal = new THREE.Color('#2dd4bf')

    for (let i = 0; i < count; i += 1) {
      const radius = 1.9 + Math.random() * 1.7
      const theta = Math.random() * Math.PI * 2
      const phi = Math.acos(2 * Math.random() - 1)
      positions[i * 3] = radius * Math.sin(phi) * Math.cos(theta)
      positions[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta)
      positions[i * 3 + 2] = radius * Math.cos(phi)

      const color = Math.random() > 0.45 ? gold : teal
      colors[i * 3] = color.r
      colors[i * 3 + 1] = color.g
      colors[i * 3 + 2] = color.b
    }

    return { particlePositions: positions, particleColors: colors }
  }, [])

  useEffect(() => {
    const onPointerMove = (event: PointerEvent) => {
      mouse.current.x = (event.clientX / window.innerWidth) * 2 - 1
      mouse.current.y = -(event.clientY / window.innerHeight) * 2 + 1
    }
    window.addEventListener('pointermove', onPointerMove, { passive: true })
    return () => window.removeEventListener('pointermove', onPointerMove)
  }, [])

  useFrame((state, delta) => {
    const elapsed = state.clock.getElapsedTime()
    const group3d = group.current
    if (group3d) {
      group3d.rotation.y += delta * 0.16
      group3d.rotation.x += (0.12 + mouse.current.y * 0.16 - group3d.rotation.x) * 0.035
      group3d.position.x += (mouse.current.x * 0.18 - group3d.position.x) * 0.035
    }

    if (wireRef.current) {
      wireRef.current.rotation.y -= delta * 0.08
      wireRef.current.rotation.z += delta * 0.035
    }

    if (ringRef.current) {
      ringRef.current.rotation.z += delta * 0.11
      ringRef.current.rotation.x = Math.PI * 0.42 + Math.sin(elapsed * 0.4) * 0.12
    }

    if (edgeRef.current) {
      const material = edgeRef.current.material as THREE.LineBasicMaterial
      material.opacity = 0.28 + Math.sin(elapsed * 1.4) * 0.08
    }

    if (goldLightRef.current) {
      goldLightRef.current.intensity = 2.5 + Math.sin(elapsed * 1.3) * 0.4
      goldLightRef.current.position.x = Math.sin(elapsed * 0.55) * 3
      goldLightRef.current.position.y = Math.cos(elapsed * 0.45) * 2.2
    }

    if (tealLightRef.current) {
      tealLightRef.current.intensity = 1.6 + Math.cos(elapsed * 1.1) * 0.25
      tealLightRef.current.position.x = Math.cos(elapsed * 0.5) * 2.6
      tealLightRef.current.position.y = Math.sin(elapsed * 0.65) * 1.8
    }
  })

  return (
    <>
      <ambientLight intensity={0.35} />
      <directionalLight position={[3, 4, 5]} intensity={2.4} color="#fff4d6" />
      <directionalLight position={[-4, -1, 3]} intensity={0.7} color="#8fd8ff" />
      <directionalLight position={[-2, -3, -4]} intensity={2.1} color="#ffb347" />
      <pointLight ref={goldLightRef} position={[2.4, 2, 2.5]} intensity={2.6} distance={12} color="#f5c542" />
      <pointLight ref={tealLightRef} position={[-2.6, -1.8, 2.5]} intensity={1.7} distance={12} color="#2dd4bf" />

      <group ref={group} position={[0, 0.08, 0]} rotation={[0.12, -0.3, 0]}>
        <mesh geometry={geometry}>
          <meshPhysicalMaterial
            color="#101018"
            metalness={1}
            roughness={0.18}
            clearcoat={1}
            clearcoatRoughness={0.1}
            reflectivity={1}
            envMapIntensity={1.35}
          />
        </mesh>

        <lineSegments ref={edgeRef} geometry={edgeGeometry} scale={1.004}>
          <lineBasicMaterial color="#f5c542" transparent opacity={0.34} />
        </lineSegments>

        <lineSegments ref={wireRef} geometry={wireGeometry}>
          <lineBasicMaterial color="#f5c542" transparent opacity={0.13} />
        </lineSegments>

        <mesh ref={ringRef} rotation={[Math.PI * 0.42, 0.2, 0]}>
          <torusGeometry args={[1.6, 0.008, 6, 128]} />
          <meshBasicMaterial color="#2dd4bf" transparent opacity={0.36} />
        </mesh>

        <points>
          <bufferGeometry>
            <bufferAttribute attach="attributes-position" args={[particlePositions, 3]} />
            <bufferAttribute attach="attributes-color" args={[particleColors, 3]} />
          </bufferGeometry>
          <pointsMaterial
            size={0.026}
            vertexColors
            transparent
            opacity={0.7}
            sizeAttenuation
            blending={THREE.AdditiveBlending}
            depthWrite={false}
          />
        </points>
      </group>
    </>
  )
}

function Scene() {
  return (
    <>
      <Suspense fallback={null}>
        <Environment resolution={256} frames={1}>
          <Lightformer intensity={2.4} position={[3, 4, 5]} scale={[10, 10, 1]} color="#fff4d6" form="rect" />
          <Lightformer intensity={0.7} position={[-4, -1, 3]} scale={[8, 8, 1]} color="#8fd8ff" form="rect" />
          <Lightformer intensity={2.1} position={[-2, -3, -4]} scale={[8, 8, 1]} color="#ffb347" form="rect" />
          <Lightformer intensity={2.6} position={[2.4, 2, 2.5]} scale={[4, 4, 1]} color="#f5c542" form="circle" />
          <Lightformer intensity={1.7} position={[-2.6, -1.8, 2.5]} scale={[4, 4, 1]} color="#2dd4bf" form="circle" />
        </Environment>
        <CrystalObject />
      </Suspense>
    </>
  )
}

export default function Hero3D({ className }: { className?: string }) {
  return (
    <div className={cn('relative h-full w-full', className)}>
      <Canvas
        camera={{ position: [0, 0, 4.8], fov: 42 }}
        dpr={[1, 2]}
        gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
        className="!absolute inset-0"
        style={{ pointerEvents: 'none' }}
      >
        <Scene />
      </Canvas>
    </div>
  )
}
