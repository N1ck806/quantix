// Isometric projection core
export function isoProject(p, scale=40, origin={x:0,y:0}) {
  // p = {x,y,z}
  const x = (p.x - p.y) * Math.cos(Math.PI/6);
  const y = (p.x + p.y) * Math.sin(Math.PI/6) - p.z;
  return { x: origin.x + x*scale, y: origin.y + y*scale };
}

export class IsoScene {
  constructor(svg, opts={}) {
    this.svg = svg;
    this.scale = opts.scale || 40;
    this.origin = opts.origin || {x: svg.clientWidth/2, y: svg.clientHeight/2};
    this.layers = {};
    this.clear();
  }
  clear() {
    while (this.svg.firstChild) this.svg.removeChild(this.svg.firstChild);
    const defs = document.createElementNS('http://www.w3.org/2000/svg','defs');
    this.svg.appendChild(defs);
    this.defs = defs;
    this.root = document.createElementNS('http://www.w3.org/2000/svg','g');
    this.svg.appendChild(this.root);
  }
  addGradient(id, stops) {
    const g = document.createElementNS('http://www.w3.org/2000/svg','linearGradient');
    g.setAttribute('id', id);
    stops.forEach(s => {
      const stop = document.createElementNS('http://www.w3.org/2000/svg','stop');
      stop.setAttribute('offset', s.offset);
      stop.setAttribute('stop-color', s.color);
      g.appendChild(stop);
    });
    this.defs.appendChild(g);
  }
  line(a,b,{color='#4fd1c5',width=1.5,dash=null}={}) {
    const pa = isoProject(a,this.scale,this.origin);
    const pb = isoProject(b,this.scale,this.origin);
    const el = document.createElementNS('http://www.w3.org/2000/svg','line');
    el.setAttribute('x1',pa.x); el.setAttribute('y1',pa.y);
    el.setAttribute('x2',pb.x); el.setAttribute('y2',pb.y);
    el.setAttribute('stroke',color); el.setAttribute('stroke-width',width);
    if (dash) el.setAttribute('stroke-dasharray',dash);
    this.root.appendChild(el);
    return el;
  }
  point(p,{r=4,color='#c084fc'}={}) {
    const pp = isoProject(p,this.scale,this.origin);
    const el = document.createElementNS('http://www.w3.org/2000/svg','circle');
    el.setAttribute('cx',pp.x); el.setAttribute('cy',pp.y); el.setAttribute('r',r);
    el.setAttribute('fill',color);
    this.root.appendChild(el);
    return el;
  }
  polygon(pts,{fill='rgba(124,140,255,0.15)',stroke='#7c8cff',strokeWidth=1}={}) {
    const d = pts.map((p,i)=>{
      const pp = isoProject(p,this.scale,this.origin);
      return (i===0?'M':'L')+pp.x+','+pp.y;
    }).join(' ')+' Z';
    const el = document.createElementNS('http://www.w3.org/2000/svg','path');
    el.setAttribute('d',d); el.setAttribute('fill',fill);
    el.setAttribute('stroke',stroke); el.setAttribute('stroke-width',strokeWidth);
    this.root.appendChild(el);
    return el;
  }
  text(p,str,{size=12,color='#eaf0fa',anchor='middle'}={}) {
    const pp = isoProject(p,this.scale,this.origin);
    const el = document.createElementNS('http://www.w3.org/2000/svg','text');
    el.setAttribute('x',pp.x); el.setAttribute('y',pp.y);
    el.setAttribute('font-size',size); el.setAttribute('fill',color);
    el.setAttribute('text-anchor',anchor); el.setAttribute('font-family','Inter,system-ui');
    el.textContent = str;
    this.root.appendChild(el);
    return el;
  }
  grid(size=3, color='rgba(255,255,255,0.08)') {
    for (let i=-size;i<=size;i++) {
      this.line({x:i,y:-size,z:0},{x:i,y:size,z:0},{color,width:1});
      this.line({x:-size,y:i,z:0},{x:size,y:i,z:0},{color,width:1});
    }
  }
  axes(len=3) {
    this.line({x:0,y:0,z:0},{x:len,y:0,z:0},{color:'#f87171',width:2});
    this.line({x:0,y:0,z:0},{x:0,y:len,z:0},{color:'#4ade80',width:2});
    this.line({x:0,y:0,z:0},{x:0,y:0,z:len},{color:'#4fd1c5',width:2});
    this.text({x:len+0.2,y:0,z:0},'X',{size:12,color:'#f87171'});
    this.text({x:0,y:len+0.2,z:0},'Y',{size:12,color:'#4ade80'});
    this.text({x:0,y:0,z:len+0.2},'Z',{size:12,color:'#4fd1c5'});
  }
}
