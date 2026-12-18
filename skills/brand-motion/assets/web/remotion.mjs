// Bundle as a Remotion entry point after putting the artwork in public/.
import React from "react";
import {registerRoot, Composition, AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, spring, interpolate} from "remotion";
const el=React.createElement;
function AppShot({name,screen,ink,paper}) {
  const frame=useCurrentFrame(), {fps,width}=useVideoConfig(), t=frame/fps;
  const travel=spring({frame,fps,config:{mass:.96,stiffness:94,damping:18}});
  const z=interpolate(t,[0,3.8],[.91,1.04],{extrapolateRight:"clamp"});
  const rise=interpolate(t,[.25,1.06],[1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
  const label={color:ink,font:"bold "+width*.1+"px sans-serif",letterSpacing:"-.055em",marginTop:"21%",transform:"translateY("+rise*180+"%)",opacity:1-rise};
  const phone={width:"48%",marginTop:"11%",borderRadius:width*.074,border:width*.012+"px solid #131218",boxShadow:"0 32px 86px #1113",
    transform:"perspective("+width*1.6+"px) translateY("+(1-travel)*149+"%) rotateY("+(1-travel)*44+"deg) rotateZ("+(-5+2*t)+"deg) scale("+z+")"};
  return el(AbsoluteFill,{style:{backgroundColor:paper,alignItems:"center",overflow:"hidden"}},
    el("div",{style:label},name),el(Img,{src:staticFile(screen),style:phone}));
}
registerRoot(()=>el(Composition,{id:"AppShot",component:AppShot,width:1080,height:1920,fps:60,durationInFrames:240,
  defaultProps:{name:"Traverse",screen:"screen.png",ink:"#171335",paper:"#b7a7ff"}}));
