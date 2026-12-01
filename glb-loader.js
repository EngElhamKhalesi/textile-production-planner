/* Local GLB loader for GitHub Pages. It intentionally implements the glTF 2.0 subset used by factory.glb. */
(function (global) {
  "use strict";
  function LocalGLTFLoader() {}
  LocalGLTFLoader.prototype.load = function (url, onLoad, onProgress, onError) {
    var THREE = global.THREE;
    fetch(new URL(url, document.baseURI).href, {cache: "no-cache"}).then(function (r) {
      if (!r.ok) throw new Error("GLB request failed: " + r.status);
      return r.arrayBuffer();
    }).then(function (buf) {
      var view = new DataView(buf);
      if (view.getUint32(0, true) !== 0x46546c67 || view.getUint32(4, true) !== 2) throw new Error("Invalid glTF binary header");
      var json, bin, off = 12;
      while (off + 8 <= buf.byteLength) { var n=view.getUint32(off,true), t=view.getUint32(off+4,true); var part=buf.slice(off+8,off+8+n); if(t===0x4e4f534a) json=JSON.parse(new TextDecoder().decode(part)); else if(t===0x004e4942) bin=part; off += 8+n; }
      if (!json || !bin) throw new Error("GLB JSON or BIN chunk missing");
      var root=new THREE.Group(), buffers=[bin], views=json.bufferViews||[], accessors=json.accessors||[], materials=json.materials||[];
      function componentSize(t){return {5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[t]||4;}
      function componentCount(t){return {SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT2:4,MAT3:9,MAT4:16}[t]||1;}
      function accessor(i){var a=accessors[i], v=views[a.bufferView], count=a.count, comps=componentCount(a.type), size=componentSize(a.componentType), stride=v.byteStride||size*comps, start=(v.byteOffset||0)+(a.byteOffset||0), arr=[];
        var dv=new DataView(bin, start, Math.max(0, (count-1)*stride+size*comps));
        for(var k=0;k<count;k++){var row=[]; for(var c=0;c<comps;c++){var q=k*stride+c*size, x; switch(a.componentType){case 5120:x=dv.getInt8(q);break;case 5121:x=dv.getUint8(q);break;case 5122:x=dv.getInt16(q,true);break;case 5123:x=dv.getUint16(q,true);break;case 5125:x=dv.getUint32(q,true);break;default:x=dv.getFloat32(q,true);} if(a.normalized){if(a.componentType===5120)x=Math.max(x/127,-1);else if(a.componentType===5121)x/=255;else if(a.componentType===5122)x=Math.max(x/32767,-1);else if(a.componentType===5123)x/=65535;} row.push(x);} arr.push(row);}
        return {data:arr,count:count,type:a.type,componentType:a.componentType};}
      function matFor(i){var m=materials[i]||{}, p=m.pbrMetallicRoughness||{}, c=p.baseColorFactor||[0.72,0.76,0.74,1]; return new THREE.MeshStandardMaterial({color:new THREE.Color(c[0],c[1],c[2]),opacity:c[3],transparent:c[3]<1,metalness:p.metallicFactor||0,roughness:p.roughnessFactor==null?.75:p.roughnessFactor,side:THREE.DoubleSide});}
      function mesh(i){var src=json.meshes[i], g=new THREE.Group(); g.name=src.name||("mesh-"+i); (src.primitives||[]).forEach(function(pr){var geo=new THREE.BufferGeometry(), pos=pr.attributes&&pr.attributes.POSITION; if(!pos)return; var pa=accessor(pos); var flat=function(x){return x.reduce(function(a,b){return a.concat(b);},[]);}; geo.setAttribute("position",new THREE.Float32BufferAttribute(flat(pa),componentCount(pa.type))); ["NORMAL","TEXCOORD_0","COLOR_0"].forEach(function(k){if(pr.attributes&&pr.attributes[k]){var a=accessor(pr.attributes[k]); var vals=flat(a); var name=k==="NORMAL"?"normal":k==="TEXCOORD_0"?"uv":"color"; geo.setAttribute(name,new THREE.Float32BufferAttribute(vals,componentCount(a.type)));}}); if(pr.indices!=null){var ix=accessor(pr.indices), vals=ix.data.reduce(function(a,b){return a.concat(b);},[]); geo.setIndex(vals);} geo.computeBoundingSphere(); g.add(new THREE.Mesh(geo,matFor(pr.material)));}); return g;}
      var meshes=(json.meshes||[]).map(mesh), nodes=json.nodes||[];
      function makeNode(i){var n=nodes[i]||{}, o=n.mesh!=null?meshes[n.mesh].clone(true):new THREE.Group(); o.name=n.name||o.name||("node-"+i); if(n.matrix)o.matrix.fromArray(n.matrix); else {if(n.translation)o.position.fromArray(n.translation); if(n.rotation)o.quaternion.fromArray(n.rotation); if(n.scale)o.scale.fromArray(n.scale);} (n.children||[]).forEach(function(c){o.add(makeNode(c));}); return o;}
      var sceneDef=(json.scenes||[])[json.scene||0]||{}; (sceneDef.nodes||[]).forEach(function(i){root.add(makeNode(i));}); onLoad({scene:root,scenes:[root],parser:{json:json}});
    }).catch(function(e){if(onError)onError(e);});
  };
  global.LocalGLTFLoader=LocalGLTFLoader;
}(window));
