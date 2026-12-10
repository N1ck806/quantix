import { IsoScene } from '../core/isometric.js';

export function renderMatrixScene(svg, m=[[1,0.5],[0,1]]) {
  const sc = new IsoScene(svg, { scale: 50, origin: { x: svg.clientWidth/2, y: svg.clientHeight*0.55 } });
  const grid = (mat, color, z) => {
    for (let i=-2;i<=2;i++) {
      const a = matmul(mat, [i,-2]); const b = matmul(mat, [i,2]);
      sc.line({x:a[0],y:a[1],z}, {x:b[0],y:b[1],z}, {color,width:1});
      const c = matmul(mat, [-2,i]); const d = matmul(mat, [2,i]);
      sc.line({x:c[0],y:c[1],z}, {x:d[0],y:d[1],z}, {color,width:1});
    }
  };
  grid([[1,0],[0,1]], 'rgba(255,255,255,0.12)', 0);
  grid(m, 'rgba(79,209,197,0.5)', 0.05);
  const e1 = matmul(m,[1,0]); const e2 = matmul(m,[0,1]);
  sc.line({x:0,y:0,z:0},{x:e1[0],y:e1[1],z:0},{color:'#f87171',width:2.5});
  sc.line({x:0,y:0,z:0},{x:e2[0],y:e2[1],z:0},{color:'#4ade80',width:2.5});
  const det = m[0][0]*m[1][1]-m[0][1]*m[1][0];
  sc.text({x:0,y:0,z:2.5}, `det = ${det.toFixed(2)}`, {size:13,color:'#c084fc'});
  return sc;
}
function matmul(m,v){ return [m[0][0]*v[0]+m[0][1]*v[1], m[1][0]*v[0]+m[1][1]*v[1]]; }
