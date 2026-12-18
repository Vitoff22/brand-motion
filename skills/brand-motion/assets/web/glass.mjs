// Deterministic WebGL lens. Pass a canvas and a loaded local THREE.Texture.
import * as THREE from "three";
export function glass(canvas, texture, width=1080, height=1920) {
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(width,height,false);
  const scene=new THREE.Scene(), camera=new THREE.OrthographicCamera(-1,1,1,-1,.1,10);
  camera.position.z=1;
  texture.colorSpace=THREE.SRGBColorSpace;
  const uniforms={art:{value:texture},aspect:{value:width/height},phase:{value:0}};
  const mat=new THREE.ShaderMaterial({uniforms,
    vertexShader:"varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}",
    fragmentShader:[
      "uniform sampler2D art;uniform float aspect,phase;varying vec2 v;",
      "void main(){vec2 c=vec2(mix(-.42,1.42,smoothstep(0.,1.,phase)),.5+.09*sin(phase*6.283));",
      "vec2 d=(v-c)*vec2(aspect,1.);float r=length(d)/.21;",
      "float inside=1.-smoothstep(.985,1.,r);float curve=sqrt(max(0.,1.-r*r));",
      "vec2 q=mix(v,c+(v-c)*(1.-.26*curve),inside);",
      "vec3 base=texture2D(art,q).rgb;vec2 ca=d*.017*inside;",
      "base.r=texture2D(art,q+ca).r;base.b=texture2D(art,q-ca).b;",
      "float gleam=pow(max(0.,dot(normalize(vec3(d,curve*.21)),normalize(vec3(-.6,.65,.38)))),18.);",
      "gl_FragColor=vec4(base+inside*(.55*gleam+.14*pow(r,12.)),1.);",
      "#include <colorspace_fragment>","}"].join("\n")});
  const geo=new THREE.PlaneGeometry(2,2);
  scene.add(new THREE.Mesh(geo,mat));
  return {render(t){uniforms.phase.value=Math.min(1,Math.max(0,t));renderer.render(scene,camera);},
    dispose(){geo.dispose();mat.dispose();renderer.dispose();}};
}
