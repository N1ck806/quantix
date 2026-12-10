import { IsoScene } from '../core/isometric.js';

export function renderCoordScene(svg, params={}) {
  const sc = new IsoScene(svg, { scale: 46, origin: { x: svg.clientWidth/2, y: svg.clientHeight*0.6 } });
  sc.grid(3);
  sc.axes(3);
  const v = params.v || {x:2,y:1,z:1.5};
  sc.line({x:0,y:0,z:0}, v, {color:'#c084fc', width:2.5});
  sc.point(v, {r:5,color:'#c084fc'});
  sc.text(v, `(${v.x},${v.y},${v.z})`, {size:11,color:'#c084fc'});
  return sc;
}
