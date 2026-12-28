// A small 3D film engine on WebGL2, with no libraries. Every frame is a pure function of time.
// World units are free; +y is up. A shot calls F.begin(), adds things to draw, and the engine lights and photographs them:
// one key light and up to two lamps with soft shadows, more small lights, light in the air, fog, darkened corners where things meet,
// then depth of field, bloom, tone and grain. A finished frame is many exposures added together, as on film (REEL.seek): the shutter
// is open for half of each frame, so what moves is blurred, and each exposure looks from a hair to the side, so edges are clean and
// shadows are as soft as the lamp is big.
"use strict";
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const ease = x => 1 - Math.pow(1 - clamp(x), 3);
const inout = x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const ramp = (t, a, d) => clamp((t - a) / d);
const pulse = (t, a, up, hold, down) => t < a ? 0 : t < a + up ? smooth((t - a) / up) : t < a + up + hold ? 1 : 1 - smooth((t - a - up - hold) / down);
const fmt = n => Math.round(n).toLocaleString("en-US");
const rng = seed => { let s = seed >>> 0 || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const wob = (t, s = 0) => Math.sin(t * .83 + s) * .5 + Math.sin(t * 1.37 + s * 2.1) * .3 + Math.sin(t * 2.11 + s * 3.7) * .2;
const flick = (t, s = 0) => 1 + .09 * Math.sin(t * 11 + s) + .07 * Math.sin(t * 17.3 + s * 2) + .05 * Math.sin(t * 29.1 + s * 5);
const vadd = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], vsub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], vmul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const vdot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], vlen = a => Math.hypot(a[0], a[1], a[2]), vnorm = a => vmul(a, 1 / (vlen(a) || 1));
const vcross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const vmix = (a, b, k) => a.map((x, i) => lerp(x, b[i], k));

// keyframes: kf(t, [[t0, value], [t1, value], ...]); values are numbers or arrays; motion is smooth through the keys
function kf(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  const n = keys.length; if (t >= keys[n - 1][0]) return keys[n - 1][1];
  let i = 0; while (t > keys[i + 1][0]) i++;
  const [t0, a] = keys[i], [t1, b] = keys[i + 1], h = t1 - t0, u = (t - t0) / h, at = j => keys[clamp(j, 0, n - 1)];
  const one = (p, q, p0, p1, tp0, tp1) => {
    const m0 = i === 0 || (p - p0) * (q - p) <= 0 ? 0 : (q - p0) / (t1 - tp0), m1 = i + 2 > n - 1 || (p1 - q) * (q - p) <= 0 ? 0 : (p1 - p) / (tp1 - t0), u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * p + (u3 - 2 * u2 + u) * h * m0 + (-2 * u3 + 3 * u2) * q + (u3 - u2) * h * m1;
  };
  const A = at(i - 1), B = at(i + 2);
  return Array.isArray(a) ? a.map((x, k) => one(x, b[k], A[1][k], B[1][k], A[0], B[0])) : one(a, b, A[1], B[1], A[0], B[0]);
}

// column-major 4 x 4
const mmul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; };
const persp = (fov, asp, n, f) => { const t = 1 / Math.tan(fov * Math.PI / 360); return new Float32Array([t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) / (n - f), -1, 0, 0, 2 * f * n / (n - f), 0]); };
const look = (e, c, up = [0, 1, 0]) => { const z = vnorm(vsub(e, c)), x = vnorm(vcross(up, z)), y = vcross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -vdot(x, e), -vdot(y, e), -vdot(z, e), 1]); };
// a placement as 12 numbers (three rows of an affine matrix): position, rotation in degrees (x, then y, then z), scale
function aff(p, r = [0, 0, 0], s = 1) {
  const S = Array.isArray(s) ? s : [s, s, s], d = Math.PI / 180, [cx, sx, cy, sy, cz, sz] = [Math.cos(r[0] * d), Math.sin(r[0] * d), Math.cos(r[1] * d), Math.sin(r[1] * d), Math.cos(r[2] * d), Math.sin(r[2] * d)];
  // R = Ry * Rx * Rz
  const m = [cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx, cx * sz, cx * cz, -sx, -sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx];
  return [m[0] * S[0], m[1] * S[1], m[2] * S[2], p[0], m[3] * S[0], m[4] * S[1], m[5] * S[2], p[1], m[6] * S[0], m[7] * S[1], m[8] * S[2], p[2]];
}
const basis = (p, x, y, z) => [x[0], y[0], z[0], p[0], x[1], y[1], z[1], p[1], x[2], y[2], z[2], p[2]];
const apply = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2] + m[3], m[4] * v[0] + m[5] * v[1] + m[6] * v[2] + m[7], m[8] * v[0] + m[9] * v[1] + m[10] * v[2] + m[11]];
const affmul = (a, b) => { const o = []; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) o.push(a[r * 4] * b[c] + a[r * 4 + 1] * b[4 + c] + a[r * 4 + 2] * b[8 + c] + (c === 3 ? a[r * 4 + 3] : 0)); return o; };

const F = (() => {
  const W = 1920, H = 1080, cv = document.getElementById("film"); cv.width = W; cv.height = H;
  const gl = cv.getContext("webgl2", { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  if (!gl || !gl.getExtension("EXT_color_buffer_float")) throw new Error("no WebGL2 with float buffers");
  gl.getExtension("OES_texture_float_linear"); const AN = gl.getExtension("EXT_texture_filter_anisotropic");
  const G = gl, STRIDE = 24;

  function prog(vs, fs) {
    const p = G.createProgram();
    for (const [k, s] of [[G.VERTEX_SHADER, vs], [G.FRAGMENT_SHADER, fs]]) { const h = G.createShader(k); G.shaderSource(h, "#version 300 es\nprecision highp float;precision highp sampler2DShadow;precision highp samplerCubeShadow;\n" + s); G.compileShader(h); if (!G.getShaderParameter(h, G.COMPILE_STATUS)) throw new Error(G.getShaderInfoLog(h) + s.slice(0, 200)); G.attachShader(p, h); }
    ["aP", "aN", "aT", "i0", "i1", "i2", "iU", "iC", "iE", "aK"].forEach((n, i) => G.bindAttribLocation(p, i, n));
    G.linkProgram(p); if (!G.getProgramParameter(p, G.LINK_STATUS)) throw new Error(G.getProgramInfoLog(p));
    const u = {}; for (let i = 0; i < G.getProgramParameter(p, G.ACTIVE_UNIFORMS); i++) { const a = G.getActiveUniform(p, i); u[a.name.replace("[0]", "")] = G.getUniformLocation(p, a.name); }
    return { p, u };
  }
  // aT.w says what a corner is: 1 has a place on the texture, 0 is a sculpted body (cloth and hide are laid on from three sides),
  // 2 is a corner of a box, whose edges are rounded by the same small radius however the box is stretched. aK is the body's own color and how open it lies.
  const VS = `in vec3 aP,aN;in vec4 aT,aK;in vec4 i0,i1,i2,iU,iC,iE;uniform mat4 uVP;uniform mat4 uG;uniform float uR;out vec3 wP,wN,vB,vM;out vec2 vT;out vec4 vC,vE,vK;out float vW;
  void main(){vec3 S=max(vec3(length(vec3(i0.x,i1.x,i2.x)),length(vec3(i0.y,i1.y,i2.y)),length(vec3(i0.z,i1.z,i2.z))),1e-6),q=aP;if(aT.w>1.5){float r=min(uR,.24*min(S.x,min(S.y,S.z)));q+=(aN-sign(aP))*r/S;}
  vec4 p=vec4(q,1.);vec3 w=vec3(dot(i0,p),dot(i1,p),dot(i2,p));w=(uG*vec4(w,1.)).xyz;wP=w;vec3 m=aN/(S*S),n=vec3(dot(i0.xyz,m),dot(i1.xyz,m),dot(i2.xyz,m));wN=mat3(uG)*n;vT=aT.w<.5?iU.zw:iU.xy+aT.xy*iU.zw;vB=aT.xyz;vM=aN;vW=aT.w;vK=aK;vC=iC;vE=iE;gl_Position=uVP*vec4(w,1.);}`;
  const NOISE = `uniform float uSd;uniform int uFew;float hash(vec2 p){p+=uSd*5.588238;return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}`;
  // the key light's shadow: first how far off the thing in the way is, then an edge as soft as that distance makes it
  const SHADE = NOISE + `uniform sampler2DShadow uSh;uniform sampler2D uShz;uniform mat4 uSVP;uniform vec3 uKp,uKd,uKc,uKk;uniform vec2 uKz;
  float lin(float z){return uKz.x*uKz.y/(uKz.y-z*(uKz.y-uKz.x));}
  float shade(vec3 wp,vec3 n){vec4 s=uSVP*vec4(wp+n*uKk.z,1.);vec3 q=s.xyz/s.w*.5+.5;if(s.w<=0.||q.x<0.||q.x>1.||q.y<0.||q.y>1.)return 1.;float a=hash(gl_FragCoord.xy)*6.283,zr=lin(q.z),zb=0.,k=0.;
    int n1=uFew>0?5:10,n2=uFew>0?6:20;for(int i=0;i<n1;i++){float d=sqrt((float(i)+.5)/float(n1))*uKk.y*2.4,b=a+float(i)*2.39996;float z=lin(texture(uShz,q.xy+d*vec2(cos(b),sin(b))).r);if(z<zr-uKk.z*.5){zb+=z;k++;}}if(k<.5)return 1.;zb/=k;
    float R=uKk.y*clamp((zr-zb)/zb*7.,.10,2.4),r=0.;for(int i=0;i<n2;i++){float d=sqrt((float(i)+.5)/float(n2))*R,b=a+float(i)*2.39996;r+=texture(uSh,vec3(q.xy+d*vec2(cos(b),sin(b)),q.z-.0004));}return r/float(n2);}
  uniform samplerCubeShadow uC0,uC1;uniform vec4 uCk[2];
  float cube(int i,vec3 l,vec3 n,float soft){vec3 v=-l+n*uCk[i].z,a=abs(v);float z=max(a.x,max(a.y,a.z));vec3 t=normalize(cross(v,abs(v.y)<.9*length(v)?vec3(0.,1.,0.):vec3(1.,0.,0.))),b=normalize(cross(v,t));float nr=uCk[i].x,fr=uCk[i].y,dz=((fr+nr)-2.*fr*nr/z)/(fr-nr)*.5+.5-.00006,r=0.,h=hash(gl_FragCoord.yx)*6.283;
    int n3=uFew>0?4:10;for(int k=0;k<n3;k++){float d=sqrt((float(k)+.5)/float(n3))*soft*length(v),c=h+float(k)*2.39996;vec4 q=vec4(v+d*(t*cos(c)+b*sin(c)),dz);r+=i==0?texture(uC0,q):texture(uC1,q);}return r/float(n3);}
  `;
  // what a sculpted figure is made of (aT.w below 0): 1 skin, 2 hair, 3 beard, 4 eye, 5 leather, 6 felt; each has its own grain and shine
  const FLESH = `float vh(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(vh(i),vh(i+vec3(1,0,0)),f.x),mix(vh(i+vec3(0,1,0)),vh(i+vec3(1,1,0)),f.x),f.y),mix(mix(vh(i+vec3(0,0,1)),vh(i+vec3(1,0,1)),f.x),mix(vh(i+vec3(0,1,1)),vh(i+vec3(1,1,1)),f.x),f.y),f.z);}
  float seen(vec3 q){return clamp(1.25-length(fwidth(q))*.9,0.,1.);}
  // the grain of a surface at a place on the body, 0..1 about .5
  float grain(int k,vec3 p,vec3 n){if(k==1){vec3 q=p*1250.;return .5+(vn(q)-.5)*.55*seen(q)+(vn(p*420.)-.5)*.35*seen(p*420.);}
    if(k==2){float u=atan(p.z,p.y-1.612)*.095+.0035*(vn(p*17.)*2.-1.);vec3 q=vec3(u*1500.,p.x*26.,p.y*22.),r=vec3(u*520.,p.x*14.,p.y*12.);return .5+(vn(q)-.5)*.8*seen(vec3(q.x,0.,0.))+(vn(r)-.5)*.7*seen(vec3(r.x,0.,0.));}
    if(k==3){float u=atan(p.z,p.x-.01)*.09+.004*(vn(p*24.)*2.-1.);vec3 q=vec3(u*1500.,p.y*34.,1.),r=vec3(u*560.,p.y*20.,5.);return .5+(vn(q)-.5)*.8*seen(vec3(q.x,0.,0.))+(vn(r)-.5)*.7*seen(vec3(r.x,0.,0.));}
    if(k==5)return .5+(vn(p*300.)-.5)*.3*seen(p*300.)+(vn(p*60.)-.5)*.25;if(k==6)return .5+(vn(p*700.)-.5)*.5*seen(p*700.)+(vn(p*180.)-.5)*.3;return .5;}
  `;
  const P_MAIN = prog(VS, SHADE + FLESH + `in vec3 wP,wN,vB,vM;in vec2 vT;in vec4 vC,vE,vK;in float vW;uniform sampler2D uTex;uniform vec3 uEye;
  uniform vec4 uLp[8];uniform vec3 uLc[8];uniform int uNL;uniform vec3 uAt,uAb;uniform vec4 uFog;uniform float uCut,uBump,uAdd,uTri;out vec4 o;
  float fb(vec3 p){return vn(p)*.55+vn(p*2.1)*.3+vn(p*4.3)*.15;}
  vec3 env(vec3 r,vec3 p,float ro){vec3 q=mix(uAb,uAt,smoothstep(-.5,.9,r.y))*2.2;float br=.35+1.3*smoothstep(.35,.7,fb(r*2.6+p*.7));if(uKc.r+uKc.g+uKc.b>0.){vec3 l=normalize(uKp-p);float d=dot(r,l);q+=uKc*(smoothstep(mix(.93,.5,ro),mix(.985,.95,ro),d)*2.6+pow(max(d,0.),3.)*.35)*br;}for(int i=0;i<uNL;i++){vec3 l=uLp[i].xyz-p;float D=length(l);float d=dot(r,l/D);q+=uLc[i]/(1.+D*D*uLp[i].w)*(smoothstep(mix(.95,.55,ro),mix(.99,.95,ro),d)*2.2+pow(max(d,0.),2.)*.30)*br;}return q;}
  void main(){vec4 t;if(vW<.5){vec3 b=pow(abs(normalize(vM)),vec3(4.));b/=b.x+b.y+b.z;vec3 q=vB*vT.x;t=vec4(texture(uTex,q.zy).rgb*b.x+texture(uTex,q.xz).rgb*b.y+texture(uTex,q.xy).rgb*b.z,1.);t.rgb=mix(t.rgb,vec3(.45),max(vW,0.)*2.2);}else{t=texture(uTex,vT);if(uTri>0.){vec3 b=pow(abs(normalize(wN)),vec3(5.));b/=b.x+b.y+b.z;t.rgb=mix(t.rgb,texture(uTex,wP.zy*uTri).rgb*b.x+texture(uTex,wP.xz*uTri).rgb*b.y+texture(uTex,wP.xy*uTri).rgb*b.z,1.);}}int mt=vW<-.5?int(.5-vW):0;float gr=mt>0?grain(mt,vB,vM):.5;if(mt>0)t.rgb=vec3(.45)*(mt==1?.94+.12*gr:mt==2||mt==3?.45+1.1*gr:mt==4?1.:.8+.4*gr);
    float a=t.a*vC.a;if(a<uCut)discard;vec3 alb=t.rgb*vC.rgb*vK.rgb;vec3 G=dot(wN,wN)>1e-14?normalize(wN):vec3(0.,1.,0.),N=G,V=normalize(uEye-wP);if(dot(N,V)<0.){N=-N;G=N;}
    if(uBump>0.&&mt!=4){float h=mt==1?gr*.16:mt==2||mt==3?gr*.42:mt==5?gr*.30:mt==6?gr*.40:dot(t.rgb,vec3(.333));vec3 dx=dFdx(wP),dy=dFdy(wP);vec3 r1=cross(dy,N),r2=cross(N,dx);float det=dot(dx,r1);vec3 nb=abs(det)*N-uBump*sign(det)*(dFdx(h)*r1+dFdy(h)*r2);if(dot(nb,nb)>1e-30)N=normalize(nb);}
    float ao=vK.a,nv=clamp(dot(N,V),0.,1.),fr=pow(1.-nv,5.),gl=vE.y*(vW<.5?mix(.10,1.,smoothstep(.02,.30,vW)):1.),ex=mix(14.,120.,clamp(gl*.55,0.,1.));if(mt>0){gl=vE.y*(mt==1?1.5:mt==2?.75:mt==3?.5:mt==4?16.:mt==5?3.2:.12);ex=mt==1?22.:mt==2||mt==3?26.:mt==4?420.:mt==5?48.:10.;}vec3 wr=mt==1?vec3(.34,.13,.06):mt==2||mt==3?vec3(.22):vec3(0.);vec3 L=mix(uAb,uAt,N.y*.5+.5)*ao,S=vec3(0.),R=reflect(-V,N);S+=mix(uAb,uAt,smoothstep(-.4,.7,R.y))*ao*(.35+2.2*fr);
    if(uKc.r+uKc.g+uKc.b>0.){vec3 l=uKp-wP;float d=length(l);l/=d;float c=dot(-l,uKd),sp=smoothstep(uKk.x,uKk.x+.8*(1.-uKk.x),c);if(sp>0.&&dot(G,l)>-.15){vec3 h=normalize(l+V);vec3 e=uKc*sp*shade(wP,G*sign(dot(G,l)+.0001))/(1.+d*d*.02);float nd=max(dot(N,l),0.);vec3 ndl=mt==1?nd*mix(vec3(1.42,.86,.70),vec3(1.),smoothstep(0.,.50,nd)):vec3(nd);L+=e*ndl*mix(1.,ao,.35);S+=e*(pow(max(dot(N,h),0.),ex)*(1.+3.*pow(1.-max(dot(V,h),0.),5.))+.05*fr)*smoothstep(0.,.15,dot(G,l));}}
    for(int i=0;i<uNL;i++){vec3 l=uLp[i].xyz-wP;float d=length(l);l/=d;vec3 e=uLc[i]/(1.+d*d*uLp[i].w);float w=.2;if(i<2&&uCk[i].x>0.){w=.06;e*=mix(uCk[i].w,1.,cube(i,l*d,G*sign(dot(G,l)+.0001),.012));}vec3 h=normalize(l+V);L+=e*clamp(vec3(dot(N,l)*(1.-w)+w)+wr*(1.-max(dot(N,l),0.))*.45,0.,2.)*mix(1.,ao,.6);S+=e*pow(max(dot(N,h),0.),ex)*(1.+3.*pow(1.-max(dot(V,h),0.),5.));}
    vec3 c=alb*L*vE.z+S*gl*vE.z+alb*vE.x;if(mt==0&&gl>1.45&&uAdd<.5){vec3 f0=clamp(alb,0.,1.);float ro=clamp(.42-.1*gl,.08,.3);vec3 F_=f0+(1.-f0)*fr;c=(alb*L*.10+env(R,wP,ro)*F_*mix(1.,ao,.6)+S*F_*.9)*vE.z+alb*vE.x*.4;}else if(mt==0&&gl>.55&&uAdd<.5){c+=env(R,wP,.3)*(.04+.5*fr)*vE.z*gl;}float D=length(uEye-wP),f=1.-exp(-uFog.a*D);if(uAdd>.5){c*=1.-f;o=vec4(c*a,0.);}else o=vec4(mix(c,uFog.rgb,f*(1.-vE.w)),a);}`);
  const P_SH = prog(VS, `in vec2 vT;in vec4 vC;uniform sampler2D uTex;uniform float uCut;out vec4 o;void main(){if(texture(uTex,vT).a*vC.a<max(uCut,.4))discard;o=vec4(1.);}`);
  const QV = `out vec2 q;void main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*2.;q=p;gl_Position=vec4(p*2.-1.,0.,1.);}`;
  const P_DOWN = prog(QV, `in vec2 q;uniform sampler2D a;uniform vec2 px;uniform float th;out vec4 o;void main(){vec3 s=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)s+=min(texture(a,q+vec2(x,y)*px).rgb,vec3(24.));s/=9.;if(th>0.){float l=max(s.r,max(s.g,s.b));s*=smoothstep(th*.6,th*1.6,l);}o=vec4(s,1.);}`);
  const P_UP = prog(QV, `in vec2 q;uniform sampler2D a,b;uniform vec2 px;uniform float w;out vec4 o;void main(){vec3 s=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)s+=texture(a,q+vec2(x,y)*px).rgb*(x==0?2.:1.)*(y==0?2.:1.);o=vec4(s/16.*w+texture(b,q).rgb,1.);}`);
  const VIEW = `uniform vec4 uT;uniform vec2 nf;uniform sampler2D dp;float dist(vec2 u){float z=texture(dp,u).r*2.-1.;return 2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x));}vec3 at(vec2 u){float d=dist(u);return vec3((u*2.-1.)*uT.xy*d,-d);}`;
  // how much of the sky each point sees: dark where a thing meets another
  const P_AO = prog(QV, NOISE + VIEW + `in vec2 q;uniform vec2 px;out vec4 o;void main(){vec3 p=at(q);if(-p.z>nf.y*.6){o=vec4(1.);return;}vec3 r1=at(q+vec2(px.x,0.))-p,r2=p-at(q-vec2(px.x,0.)),u1=at(q+vec2(0.,px.y))-p,u2=p-at(q-vec2(0.,px.y));vec3 n=normalize(cross(abs(r1.z)<abs(r2.z)?r1:r2,abs(u1.z)<abs(u2.z)?u1:u2));
    float R=uT.z*-p.z,a=hash(gl_FragCoord.xy)*6.283,s=0.;int n_=uFew>0?6:18;for(int i=0;i<n_;i++){float k=(float(i)+.5)/float(n_),b=a+float(i)*2.39996;vec2 u=q+k*uT.z*.5/uT.xy*vec2(cos(b),sin(b));vec3 v=at(u)-p;float d=length(v);s+=max(0.,dot(v,n)/d-.10)*smoothstep(R*1.4,0.,d);}o=vec4(clamp(1.-s/float(n_)*uT.w,0.,1.));}`);
  // light caught by the dust between the lens and the scene, from the key light and the lamps, with the shadows cut out of it
  const P_AIR = prog(QV, SHADE + VIEW + `in vec2 q;uniform vec3 uE,uX,uY,uZ;uniform vec2 uV;uniform vec4 uLp[8];uniform vec3 uLc[8];uniform int uNL;out vec4 o;void main(){vec3 d=normalize(uX*(q.x*2.-1.)*uT.x+uY*(q.y*2.-1.)*uT.y-uZ);float D=min(dist(q)/dot(d,-uZ),uV.y),fn=uFew>0?7.:22.,st=D/fn,j=hash(gl_FragCoord.xy);vec3 s=vec3(0.);
    for(int i=0;i<int(fn);i++){vec3 p=uE+d*st*(float(i)+j);vec3 l=uKp-p;float r=length(l);l/=r;float c=dot(-l,uKd),sp=smoothstep(uKk.x,uKk.x+.8*(1.-uKk.x),c);if(sp>0.){vec4 w=uSVP*vec4(p,1.);vec3 z=w.xyz/w.w*.5+.5;float g=dot(d,l);s+=uKc*sp*texture(uSh,vec3(z.xy,z.z-.0006))/(1.+r*r*.02)*(.45+.9*pow(max(g,0.),6.));}
      for(int k=0;k<uNL&&k<2;k++)if(uCk[k].x>0.){vec3 m=uLp[k].xyz-p;float e=length(m);vec3 a=abs(m);float zz=max(a.x,max(a.y,a.z)),nr=uCk[k].x,fr=uCk[k].y,dz=((fr+nr)-2.*fr*nr/zz)/(fr-nr)*.5+.5-.0002;s+=uLc[k]/(1.+e*e*uLp[k].w)*(k==0?texture(uC0,vec4(-m,dz)):texture(uC1,vec4(-m,dz)))*.5;}}
    o=vec4(s*st*uV.x,1.);}`);
  const P_MIX = prog(QV, VIEW + `in vec2 q;uniform sampler2D a,ao,air;uniform vec2 px;uniform float fg;out vec4 o;void main(){float d=dist(q),s=0.,w=0.;vec3 v=vec3(0.);float vw=0.;for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){vec2 u=q+vec2(x,y)*px;float k=exp(-abs(dist(u)-d)/(d*.03));s+=texture(ao,u).r*k;w+=k;vec2 u2=q+vec2(x,y)*px*2.;float k2=exp(-abs(dist(u2)-d)/(d*.12))+.001;v+=texture(air,u2).rgb*k2;vw+=k2;}
    vec3 c=texture(a,q).rgb;float l=max(c.r,max(c.g,c.b)),m=mix(1.,s/w,exp(-fg*d)*(1.-smoothstep(.8,2.4,l)));o=vec4(c*m+v/vw,1.);}`);
  const P_DOF = prog(QV, `in vec2 q;uniform sampler2D a,dp;uniform vec3 lens;uniform vec2 nf;uniform float uSd;uniform int uFew;out vec4 o;
  float dist(vec2 u){float z=texture(dp,u).r*2.-1.;return 2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x));}float coc(float d){return clamp((1./lens.x-1./d)*lens.y,-lens.z,lens.z);}
  void main(){float d0=dist(q),c0=abs(coc(d0));vec3 s=texture(a,q).rgb;float w=1.;float R=lens.z;if(lens.y>0.){float j=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)*6.283;int n=uFew>0?28:72;for(int i=1;i<n;i++){float r=sqrt((float(i)-fract(uSd*.618+j))/float(n))*R,b=float(i)*2.39996+(uFew>0?j+uSd*1.9416:j*.08);vec2 u=q+r*vec2(cos(b)*.5625,sin(b));float d=dist(u),c=abs(coc(d));if(d>d0)c=min(c,c0*1.6);float k=smoothstep(r-.0012,r+.0012,c);s+=min(texture(a,u).rgb,vec3(14.))*k;w+=k;}}o=vec4(s/w,1.);}`);
  // the last stage is the grade (grade.js holds its numbers): light -> film curve (AgX, so bright colors go to white instead of
  // changing hue) -> one palette in OKLab: cool shadows, cream highlights, hues drawn together, the loudest colors held back
  const P_OUT = prog(QV, `in vec2 q;uniform sampler2D a,b;uniform float bl,ex,vg,gr,fade,seed,sat,flash;uniform vec3 tint,lift,halo;uniform vec2 crv;uniform vec4 chr;uniform vec3 shd,hil;uniform vec4 hue[6];out vec4 o;
  float h(vec2 p){vec3 x=fract(vec3(p.xyx)*.1031);x+=dot(x,x.yzx+33.33);return fract((x.x+x.y)*x.z);}
  vec3 film(vec3 v){v=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104)*max(v,0.);
    v=clamp((log2(max(v,1e-10))+12.47393)/16.499999,0.,1.);vec3 x=v*v,y=x*x;v=15.5*y*x-40.14*y*v+31.96*y-6.868*x*v+.4298*x+.1191*v-.00232;
    v=pow(max(v,0.),vec3(crv.x));float l=dot(v,vec3(.2126,.7152,.0722));v=l+(v-l)*crv.y;
    v=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116)*v;return pow(max(v,0.),vec3(2.2));}
  vec3 lab(vec3 c){vec3 m=pow(max(mat3(.4122214708,.2119034982,.0883024619,.5363325363,.6806995451,.2817188376,.0514459929,.1073969566,.6299787005)*c,0.),vec3(1./3.));return mat3(.2104542553,1.9779984951,.0259040371,.7936177850,-2.4285922050,.7827717662,-.0040720468,.4505937099,-.8086757660)*m;}
  vec3 rgb(vec3 c){vec3 m=mat3(1.,1.,1.,.3963377774,-.1055613458,-.0894841775,.2158037573,-.0638541728,-1.2914855480)*c;m=m*m*m;return mat3(4.0767416621,-1.2684380046,-.0041960863,-3.3077115913,2.6097574011,-.7034186147,.2309699292,-.3413193965,1.7076147010)*m;}
  void main(){vec2 c=q-.5;vec3 g0=texture(b,q).rgb;vec3 s=texture(a,q).rgb+g0*bl*halo;s=s*ex*tint+flash*vec3(1.,.74,.44);float red=smoothstep(.58,.80,(s.r-max(s.g,s.b))/max(s.r,1e-4));s*=mix(1.,1.9/max(1.9,s.r),red);s*=1.-vg*smoothstep(.2,.95,length(c*vec2(1.25,1.)));s=film(s);
    vec3 k=lab(s);float C=length(k.yz),H=atan(k.z,k.y),d=0.,m=1.;for(int i=0;i<6;i++){float e=H-hue[i].x;e-=6.2831853*floor(e/6.2831853+.5);float w=exp(-e*e/(hue[i].y*hue[i].y));d+=hue[i].z*w;m*=1.+(hue[i].w-1.)*w;}
    float loud=smoothstep(chr.z,chr.w,C);H+=d*(1.-loud);C*=mix(m,1.,loud*.6)*sat*chr.x;float r=H-.52;r-=6.2831853*floor(r/6.2831853+.5);r=exp(-r*r/.07)*smoothstep(.075,.15,C)*smoothstep(.45,.62,k.x);k.x*=1.-.17*r;C*=1.+.42*r;C=C/pow(1.+pow(C/chr.y,4.),.25);
    float lo=1.-smoothstep(.08,.55,k.x),hi=smoothstep(.55,.95,k.x);k.yz=vec2(cos(H),sin(H))*C+shd.xy*lo*smoothstep(.0,.12,k.x)+hil.xy*hi;
    s=rgb(k);float l=dot(s,vec3(.2126,.7152,.0722));s=s+lift*(1.-l)*(1.-l);s=pow(clamp(s,0.,1.),vec3(1./2.2));
    float g=h(gl_FragCoord.xy+seed*vec2(37.7,91.3))+h(gl_FragCoord.yx*1.3+seed*vec2(11.1,53.9))-1.;s+=g*gr*(.35+.65*(1.-l));o=vec4(s*fade,1.);}`);

  const P_ADD = prog(QV, `in vec2 q;uniform sampler2D a;uniform float k;out vec4 o;void main(){vec3 c=texture(a,q).rgb;float m=max(c.r,max(c.g,c.b));if(!(m>=0.&&m<1e6)){c=vec3(0.);m=0.;float w=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 z=texelFetch(a,ivec2(gl_FragCoord.xy)+ivec2(x,y)*2,0).rgb;if(z.r>=0.&&z.r<1e3){c+=z;w++;}}c/=max(w,1.);}o=vec4(c*min(1.,9./max(m,1e-4))*k,1.);}`);

  // ---- targets
  const tex2 = (w, h, inf, f, ty, filt) => { const t = G.createTexture(); G.bindTexture(G.TEXTURE_2D, t); G.texImage2D(G.TEXTURE_2D, 0, inf, w, h, 0, f, ty, null); for (const [k, v] of [[G.TEXTURE_MIN_FILTER, filt], [G.TEXTURE_MAG_FILTER, filt], [G.TEXTURE_WRAP_S, G.CLAMP_TO_EDGE], [G.TEXTURE_WRAP_T, G.CLAMP_TO_EDGE]]) G.texParameteri(G.TEXTURE_2D, k, v); return t; };
  const fbo = (c, d) => { const f = G.createFramebuffer(); G.bindFramebuffer(G.FRAMEBUFFER, f); if (c) G.framebufferTexture2D(G.FRAMEBUFFER, G.COLOR_ATTACHMENT0, G.TEXTURE_2D, c, 0); if (d) G.framebufferTexture2D(G.FRAMEBUFFER, G.DEPTH_ATTACHMENT, G.TEXTURE_2D, d, 0); return f; };
  const ms = G.createFramebuffer(); G.bindFramebuffer(G.FRAMEBUFFER, ms);
  for (const [fmt_, at] of [[G.RGBA16F, G.COLOR_ATTACHMENT0], [G.DEPTH_COMPONENT24, G.DEPTH_ATTACHMENT]]) { const r = G.createRenderbuffer(); G.bindRenderbuffer(G.RENDERBUFFER, r); G.renderbufferStorageMultisample(G.RENDERBUFFER, 4, fmt_, W, H); G.framebufferRenderbuffer(G.FRAMEBUFFER, at, G.RENDERBUFFER, r); }
  const cT = tex2(W, H, G.RGBA16F, G.RGBA, G.HALF_FLOAT, G.LINEAR), dT = tex2(W, H, G.DEPTH_COMPONENT24, G.DEPTH_COMPONENT, G.UNSIGNED_INT, G.NEAREST), rF = fbo(cT, dT), fT = tex2(W, H, G.RGBA16F, G.RGBA, G.HALF_FLOAT, G.LINEAR), fF = fbo(fT), sumT = tex2(W, H, G.RGBA32F, G.RGBA, G.FLOAT, G.NEAREST), sumF = fbo(sumT);
  const aT_ = tex2(W, H, G.R8, G.RED, G.UNSIGNED_BYTE, G.LINEAR), aF = fbo(aT_), vT_ = tex2(W >> 1, H >> 1, G.RGBA16F, G.RGBA, G.HALF_FLOAT, G.LINEAR), vF = fbo(vT_), xT = tex2(W, H, G.RGBA16F, G.RGBA, G.HALF_FLOAT, G.LINEAR), xF = fbo(xT);
  const CN = 1024, cubes = [0, 1].map(() => { const t = G.createTexture(); G.bindTexture(G.TEXTURE_CUBE_MAP, t); for (let i = 0; i < 6; i++) G.texImage2D(G.TEXTURE_CUBE_MAP_POSITIVE_X + i, 0, G.DEPTH_COMPONENT24, CN, CN, 0, G.DEPTH_COMPONENT, G.UNSIGNED_INT, null); for (const [k, v] of [[G.TEXTURE_MIN_FILTER, G.LINEAR], [G.TEXTURE_MAG_FILTER, G.LINEAR], [G.TEXTURE_WRAP_S, G.CLAMP_TO_EDGE], [G.TEXTURE_WRAP_T, G.CLAMP_TO_EDGE], [G.TEXTURE_COMPARE_MODE, G.COMPARE_REF_TO_TEXTURE]]) G.texParameteri(G.TEXTURE_CUBE_MAP, k, v);
    return { t, f: [0, 1, 2, 3, 4, 5].map(i => { const f = G.createFramebuffer(); G.bindFramebuffer(G.FRAMEBUFFER, f); G.framebufferTexture2D(G.FRAMEBUFFER, G.DEPTH_ATTACHMENT, G.TEXTURE_CUBE_MAP_POSITIVE_X + i, t, 0); G.drawBuffers([G.NONE]); return f; }) }; });
  const CDIR = [[[1, 0, 0], [0, -1, 0]], [[-1, 0, 0], [0, -1, 0]], [[0, 1, 0], [0, 0, 1]], [[0, -1, 0], [0, 0, -1]], [[0, 0, 1], [0, -1, 0]], [[0, 0, -1], [0, -1, 0]]];
  const zSam = G.createSampler(); for (const [k, v] of [[G.TEXTURE_MIN_FILTER, G.NEAREST], [G.TEXTURE_MAG_FILTER, G.NEAREST], [G.TEXTURE_WRAP_S, G.CLAMP_TO_EDGE], [G.TEXTURE_WRAP_T, G.CLAMP_TO_EDGE], [G.TEXTURE_COMPARE_MODE, G.NONE]]) G.samplerParameteri(zSam, k, v);
  const SHN = 3072, sT = tex2(SHN, SHN, G.DEPTH_COMPONENT24, G.DEPTH_COMPONENT, G.UNSIGNED_INT, G.LINEAR); G.texParameteri(G.TEXTURE_2D, G.TEXTURE_COMPARE_MODE, G.COMPARE_REF_TO_TEXTURE);
  const sF = fbo(null, sT); G.drawBuffers([G.NONE]);
  const mips = [1, 2, 3, 4, 5, 6].map(k => { const w = W >> k, h = H >> k, a = tex2(w, h, G.RGBA16F, G.RGBA, G.HALF_FLOAT, G.LINEAR), b = tex2(w, h, G.RGBA16F, G.RGBA, G.HALF_FLOAT, G.LINEAR); return { w, h, a, b, fa: fbo(a), fb: fbo(b) }; });
  const nil = G.createVertexArray();

  // ---- resources
  function mesh(pos, nor, uv, idx, col, dyn) { // uv: 2 numbers a corner, or 4 (see the vertex program); col: its own color and openness, 4 numbers
    const vao = G.createVertexArray(), bs = []; G.bindVertexArray(vao);
    [[pos, 3, 0], [nor, 3, 1], [uv, uv.length * 3 / pos.length, 2], [col, 4, 9]].forEach(([d, n, i]) => { if (!d) return; const b = G.createBuffer(); bs[i] = b; G.bindBuffer(G.ARRAY_BUFFER, b); G.bufferData(G.ARRAY_BUFFER, d instanceof Float32Array ? d : new Float32Array(d), dyn && i < 2 ? G.DYNAMIC_DRAW : G.STATIC_DRAW); G.enableVertexAttribArray(i); G.vertexAttribPointer(i, n, G.FLOAT, false, 0, 0); });
    const e = G.createBuffer(); G.bindBuffer(G.ELEMENT_ARRAY_BUFFER, e); G.bufferData(G.ELEMENT_ARRAY_BUFFER, new Uint32Array(idx), G.STATIC_DRAW);
    for (let i = 3; i < 9; i++) { G.enableVertexAttribArray(i); G.vertexAttribDivisor(i, 1); }
    G.bindVertexArray(null); return { vao, n: idx.length, bs };
  }
  const reshape = (m, pos, nor) => { G.bindVertexArray(null); G.bindBuffer(G.ARRAY_BUFFER, m.bs[0]); G.bufferData(G.ARRAY_BUFFER, pos, G.DYNAMIC_DRAW); G.bindBuffer(G.ARRAY_BUFFER, m.bs[1]); G.bufferData(G.ARRAY_BUFFER, nor, G.DYNAMIC_DRAW); };
  function grid(nx, ny, f) { // f(u, v) -> [x, y, z]; normals from the surface itself
    const p = [], n = [], t = [], ix = [], e = 1e-3;
    for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const u = i / nx, w = j / ny, a = f(u, w), b = f(u + e, w), c = f(u, w + e); p.push(...a); n.push(...vnorm(vcross(vsub(b, a), vsub(c, a)))); t.push(u, 1 - w); }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; ix.push(a, b, d, a, d, c); }
    return mesh(p, n, t, ix);
  }
  const quad = grid(1, 1, (u, v) => [u - .5, v - .5, 0]);
  const box = (() => { // six faces with a rounded rim: each corner of the grid is a corner of the box plus the way its rounding leans
    const p = [], n = [], t = [], ix = [], A = [-45, -22.5, 0, 0, 22.5, 45].map(d => Math.tan(d * Math.PI / 180)), sg = [-1, -1, -1, 1, 1, 1];
    for (const [nx, ux, vx] of [[[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [-1, 0, 0], [0, 1, 0]], [[1, 0, 0], [0, 0, -1], [0, 1, 0]], [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], [[0, 1, 0], [1, 0, 0], [0, 0, -1]], [[0, -1, 0], [1, 0, 0], [0, 0, 1]]]) { const b = p.length / 3; for (let j = 0; j < 6; j++) for (let i = 0; i < 6; i++) { p.push(...[0, 1, 2].map(k => (nx[k] + ux[k] * sg[i] + vx[k] * sg[j]) * .5)); n.push(...vnorm([0, 1, 2].map(k => nx[k] + ux[k] * A[i] + vx[k] * A[j]))); t.push(sg[i] * .5 + .5, .5 - sg[j] * .5, 0, 2); } for (let j = 0; j < 5; j++) for (let i = 0; i < 5; i++) { const q = b + j * 6 + i; ix.push(q, q + 1, q + 7, q, q + 7, q + 6); } }
    return mesh(p, n, t, ix); })();
  const cube = (() => { const p = [], n = [], t = [], ix = []; for (const [nx, ux, vx] of [[[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [-1, 0, 0], [0, 1, 0]], [[1, 0, 0], [0, 0, -1], [0, 1, 0]], [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], [[0, 1, 0], [1, 0, 0], [0, 0, -1]], [[0, -1, 0], [1, 0, 0], [0, 0, 1]]]) { const b = p.length / 3; for (const [u, v] of [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]]) { p.push(...[0, 1, 2].map(k => nx[k] * .5 + ux[k] * u + vx[k] * v)); n.push(...nx); t.push(u + .5, .5 - v); } ix.push(b, b + 1, b + 2, b, b + 2, b + 3); } return mesh(p, n, t, ix); })();
  const ball = grid(24, 14, (u, v) => { const a = u * 6.28318, b = (v - .5) * 3.14159; return [Math.cos(b) * Math.cos(a) * .5, Math.sin(b) * .5, -Math.cos(b) * Math.sin(a) * .5]; });
  const tube = grid(18, 1, (u, v) => [Math.cos(u * 6.28318) * .5, v - .5, -Math.sin(u * 6.28318) * .5]);
  const disc = grid(40, 1, (u, v) => [Math.cos(u * 6.28318) * .5 * (1 - v * .9999), 0, -Math.sin(u * 6.28318) * .5 * (1 - v * .9999)]);
  function texture(src, o = {}) { // src: canvas, image or null (solid)
    const t = G.createTexture(); G.bindTexture(G.TEXTURE_2D, t); G.pixelStorei(G.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    G.texImage2D(G.TEXTURE_2D, 0, G.SRGB8_ALPHA8, G.RGBA, G.UNSIGNED_BYTE, src); G.generateMipmap(G.TEXTURE_2D);
    G.texParameteri(G.TEXTURE_2D, G.TEXTURE_MIN_FILTER, G.LINEAR_MIPMAP_LINEAR); G.texParameteri(G.TEXTURE_2D, G.TEXTURE_MAG_FILTER, G.LINEAR); if (AN) G.texParameterf(G.TEXTURE_2D, AN.TEXTURE_MAX_ANISOTROPY_EXT, 12);
    const w = o.repeat ? G.REPEAT : G.CLAMP_TO_EDGE; G.texParameteri(G.TEXTURE_2D, G.TEXTURE_WRAP_S, w); G.texParameteri(G.TEXTURE_2D, G.TEXTURE_WRAP_T, w); return t;
  }
  const retex = (t, src) => { G.bindTexture(G.TEXTURE_2D, t); G.texImage2D(G.TEXTURE_2D, 0, G.SRGB8_ALPHA8, G.RGBA, G.UNSIGNED_BYTE, src); G.generateMipmap(G.TEXTURE_2D); };
  const canvas = (w, h, f) => { const c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d", { willReadFrequently: false }); f(x, w, h); return c; };
  const white = texture(canvas(4, 4, x => { x.fillStyle = "#fff"; x.fillRect(0, 0, 4, 4); }));

  // ---- instances: 24 numbers each: placement 12, texture window 4, color 4, [glow, shine, lit, ignore fog]
  class Set_ {
    constructor(cap = 64) { this.a = new Float32Array(cap * STRIDE); this.n = 0; this.buf = null; this.dirty = true; }
    clear() { this.n = 0; this.dirty = true; return this; }
    put(m, c = [1, 1, 1, 1], e = [0, 0, 1, 0], uv = [0, 0, 1, 1]) {
      if ((this.n + 1) * STRIDE > this.a.length) { const b = new Float32Array(this.a.length * 2); b.set(this.a); this.a = b; }
      const o = this.n++ * STRIDE, a = this.a; for (let i = 0; i < 12; i++) a[o + i] = m[i]; for (let i = 0; i < 4; i++) { a[o + 12 + i] = uv[i]; a[o + 16 + i] = c[i] ?? 1; a[o + 20 + i] = e[i] ?? (i === 2 ? 1 : 0); } this.dirty = true; return this;
    }
    upload() { if (!this.buf) this.buf = G.createBuffer(); G.bindBuffer(G.ARRAY_BUFFER, this.buf); if (this.dirty) { G.bufferData(G.ARRAY_BUFFER, this.a.subarray(0, this.n * STRIDE), G.DYNAMIC_DRAW); this.dirty = false; } }
  }
  const I16 = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  const m16 = a => new Float32Array([a[0], a[4], a[8], 0, a[1], a[5], a[9], 0, a[2], a[6], a[10], 0, a[3], a[7], a[11], 1]);

  // ---- type: one atlas per typeface
  const CH = " !\"#$%&'()*+,-./0123456789:;=?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz·×¢“”‘’–…é£", fonts = {};
  function font(name, css, weight = 400, style = "normal") {
    const cell = 200, cols = 20, rows = Math.ceil(CH.length / cols), adv = {};
    const c = canvas(cols * cell, rows * cell, x => { x.fillStyle = "#fff"; x.font = `${style} ${weight} 140px "${css}"`; x.textBaseline = "alphabetic"; [...CH].forEach((ch, i) => { const w = x.measureText(ch).width; adv[ch] = w / 140; x.fillText(ch, (i % cols) * cell + (cell - w) / 2, Math.floor(i / cols) * cell + 145); }); });
    fonts[name] = { chars: CH, t: texture(c), adv, cell, cols, rows, W: c.width, H: c.height };
  }
  const textWidth = (s, size, f = "type", track = 0) => [...s].reduce((w, c) => w + (fonts[f].adv[c] ?? .5) * size + track * size, 0) - track * size;

  // ---- one frame
  let calls, cam, L, fogc, amb, key, look_, sets = {}, bg;
  const pool = [], bufs = () => { let s = pool.find(p => !p.used); if (!s) { s = new Set_(256); pool.push(s); } s.used = true; return s.clear(); };
  function begin(o = {}) {
    pool.forEach(p => { p.used = false; }); API.frame++; calls = []; L = []; sets = {};
    cam = { p: [0, 0, 5], t: [0, 0, 0], fov: 36, roll: 0, focus: null, blur: 0, near: .05, far: 400 };
    fogc = o.fog || [0, 0, 0, 0]; amb = o.amb || [[.05, .05, .06], [.02, .02, .02]]; key = null; bg = o.bg || fogc.slice(0, 3);
    look_ = Object.assign({ bloom: .55, th: 1, ex: 1, vig: .75, grain: .014, fade: 1, sat: 1, flash: 0, tint: [1, 1, 1], lift: [.004, .0035, .005] }, o.look || {});
  }
  const camera = (p, t, o = {}) => { Object.assign(cam, { p, t }, o); };
  const light = (p, c, k = .1, o) => { if (o && o.shadow && L.filter(l => l[3]).length < 2) L.unshift([p, c, k, Object.assign({ near: .06, far: 24, bias: .02, fill: .0 }, o)]); else if (L.length < 8) L.push([p, c, k]); }; // {shadow: true}: a lamp whose light things stand in the way of
  const keylight = (p, t, c, o = {}) => { key = Object.assign({ p, t, c, fov: 60, soft: .006, bias: .012, near: .3, far: 60 }, o); };
  const draw = (msh, set, o = {}) => { if (set.n) calls.push(Object.assign({ msh, set, tex: white, cut: 0, bump: 0, blend: null, cast: true, g: null }, o)); };
  // one-off: things that share a mesh, a texture and a blend are gathered into one call
  function put(msh, tex, m, c, e, uv, o = {}) { const id = [msh.vao.__i ??= ++put.k, tex.__i ??= ++put.k, o.blend || "", o.cut || 0, o.bump || 0, o.cast === false ? 0 : 1, o.order || 0, o.r ?? "", o.lamp ?? "", o.tri || 0].join(); let s = sets[id]; if (!s) { s = sets[id] = bufs(); calls.push({ msh, set: s, tex, cut: o.cut || 0, bump: o.bump || 0, blend: o.blend || null, cast: o.cast !== false && !o.blend, order: o.order || 0, r: o.r ?? .012, lamp: o.lamp, tri: o.tri || 0, g: null }); } s.put(m, c, e, uv); }
  put.k = 0;
  const bas = () => { const z = vnorm(vsub(cam.p, cam.t)), x = vnorm(vcross([0, 1, 0], z)); return [x, vcross(z, x), z]; };
  // text in the world: at p, reading along r with letters standing along u
  function text(s, p, size, o = {}) {
    const f = fonts[o.f || "type"], r = o.r || [1, 0, 0], u = o.u || [0, 1, 0], tr = o.track || 0, w = textWidth(s, size, o.f, tr), c = o.c || [1, 1, 1, 1], e = [o.e ?? 1, 0, o.lit ?? 0, o.nofog ? 1 : 0], q = size * f.cell / 140, z = vcross(r, u);
    let x = -w * (o.align ?? .5); if (c[3] <= 0) return;
    for (const ch of s) { const i = CH.indexOf(ch), a = (f.adv[ch] ?? .5) * size; if (i >= 0 && ch !== " ") { const cx = x + a / 2, cy = size * (.725 * f.cell / 140 - .5 * f.cell / 140) ; const P = [0, 1, 2].map(k => p[k] + r[k] * cx + u[k] * (q * .5 - q * (200 - 145) / 200)); put(quad, f.t, basis(P, vmul(r, q), vmul(u, q), z), c, e, [(i % f.cols) * f.cell / f.W, Math.floor(i / f.cols) * f.cell / f.H, f.cell / f.W, f.cell / f.H], { blend: o.blend || "alpha", cast: false, order: o.order || 0 }); } x += a + tr * size; }
    return w;
  }
  // type as metal: letters with thickness that stand in the set, take its light and throw shadows. o.edge colors the sides
  function solid(s, p, size, o = {}) {
    const f = fonts[o.f || "type"], r = o.r || [1, 0, 0], u = o.u || [0, 1, 0], z = vcross(r, u), n = o.layers || 9, d = (o.depth ?? .16) * size, w = textWidth(s, size, o.f, o.track || 0), q = size * f.cell / 140, c = o.c || [1, 1, 1, 1], g = o.edge || [c[0] * .45, c[1] * .4, c[2] * .35, 1]; let x = -w * (o.align ?? .5);
    for (const ch of s) { const i = CH.indexOf(ch), a = (f.adv[ch] ?? .5) * size; if (i >= 0 && ch !== " ") for (let k = 0; k < n; k++) { const h = k === n - 1, P = [0, 1, 2].map(j => p[j] + r[j] * (x + a / 2) + u[j] * q * .225 + z[j] * d * (k / (n - 1) - .5)); put(quad, f.t, basis(P, vmul(r, q), vmul(u, q), z), h ? c : g, [h ? o.e || 0 : (o.e || 0) * .3, o.shine ?? .9, 1, 0], [(i % f.cols) * f.cell / f.W, Math.floor(i / f.cols) * f.cell / f.H, f.cell / f.W, f.cell / f.H], { cut: .5 }); } x += a + (o.track || 0) * size; }
    return w;
  }
  // a sprite that always faces the camera
  function sprite(tex, p, w, h, c = [1, 1, 1, 1], o = {}) { const [x, y, z] = bas(), a = (o.rot || 0) * Math.PI / 180, X = vadd(vmul(x, Math.cos(a)), vmul(y, Math.sin(a))), Y = vadd(vmul(x, -Math.sin(a)), vmul(y, Math.cos(a))); put(quad, tex, basis(p, vmul(X, w), vmul(Y, h), z), c, [o.e ?? 1, 0, o.lit ?? 0, o.nofog ? 1 : 0], o.uv, { blend: o.blend === undefined ? "add" : o.blend, cut: o.cut || 0, cast: false, order: o.order || 0 }); }

  function bindSet(c) {
    G.bindVertexArray(c.msh.vao); c.set.upload();
    for (let i = 0; i < 6; i++) G.vertexAttribPointer(3 + i, 4, G.FLOAT, false, STRIDE * 4, i * 16);
    G.activeTexture(G.TEXTURE0); G.bindTexture(G.TEXTURE_2D, c.tex);
  }
  function full(P, f, w, h, tx, un) { G.bindFramebuffer(G.FRAMEBUFFER, f); G.viewport(0, 0, w, h); G.useProgram(P.p); tx.forEach((t, i) => { G.activeTexture(G.TEXTURE0 + i); G.bindTexture(G.TEXTURE_2D, t[1]); G.uniform1i(P.u[t[0]], i); }); for (const k in un) { const v = un[k], u = P.u[k]; if (u == null) continue; v instanceof Float32Array ? G.uniform4fv(u, v) : Array.isArray(v) ? G[`uniform${v.length}fv`](u, v) : k === "uFew" ? G.uniform1i(u, v) : G.uniform1f(u, v); } G.bindVertexArray(nil); G.drawArrays(G.TRIANGLES, 0, 3); }
  // the i-th of n exposures of one frame; develop() then turns their sum into the picture
  const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
  function end(seed = 0) { expose(0, 1); develop(fT, seed); }
  function expose(ei, en) {
    const few = en > 7 ? 1 : 0, sd = en > 1 ? ei + 1 : 0, jx = en > 1 ? (halton(ei + 1, 2) - .5) * 1.15 : 0, jy = en > 1 ? (halton(ei + 1, 3) - .5) * 1.15 : 0;
    if (en > 1) { // the lamps have a size: each exposure is lit from another point of them
      const a = ei * 2.39996 + .7, d = Math.sqrt((ei + .5) / en), off = (dir, R) => { const x = vnorm(vcross(Math.abs(dir[1]) > .95 ? [1, 0, 0] : [0, 1, 0], dir)), y = vcross(dir, x); return vadd(vmul(x, Math.cos(a) * d * R), vmul(y, Math.sin(a) * d * R)); };
      if (key) { const q = vsub(key.t, key.p); key = Object.assign({}, key, { p: vadd(key.p, off(vnorm(q), vlen(q) * (key.size ?? .016))) }); }
      L.forEach(l => { if (l[3]) l[0] = vadd(l[0], off(vnorm([.3, 1, .2]), l[3].size ?? .022)); });
    }
    calls.forEach((c, i) => { c.i = i; }); G.vertexAttrib4f(9, 1, 1, 1, 1); L.sort((a, b) => (b[3] ? 1 : 0) - (a[3] ? 1 : 0));
    const solid = calls.filter(c => !c.blend), soft = calls.filter(c => c.blend).sort((a, b) => (a.order || 0) - (b.order || 0) || a.i - b.i);
    G.enable(G.DEPTH_TEST); G.disable(G.BLEND); G.depthMask(true); G.disable(G.CULL_FACE);
    let svp = I16;
    if (key) {
      svp = mmul(persp(key.fov, 1, key.near, key.far), look(key.p, key.t, Math.abs(vnorm(vsub(key.t, key.p))[1]) > .98 ? [0, 0, -1] : [0, 1, 0]));
      G.bindFramebuffer(G.FRAMEBUFFER, sF); G.viewport(0, 0, SHN, SHN); G.clear(G.DEPTH_BUFFER_BIT); G.useProgram(P_SH.p); G.uniform1i(P_SH.u.uTex, 0); G.uniformMatrix4fv(P_SH.u.uVP, false, svp); G.enable(G.POLYGON_OFFSET_FILL); G.polygonOffset(1.5, 2);
      for (const c of solid) if (c.cast) { bindSet(c); G.uniform1f(P_SH.u.uR, c.r ?? .012); G.uniform1f(P_SH.u.uCut, c.cut); G.uniformMatrix4fv(P_SH.u.uG, false, c.g ? m16(c.g) : I16); G.drawElementsInstanced(G.TRIANGLES, c.msh.n, G.UNSIGNED_INT, 0, c.set.n); }
      G.disable(G.POLYGON_OFFSET_FILL);
    }
    L.forEach((l, k) => { if (!l[3]) return; const pr = persp(90, 1, l[3].near, l[3].far); G.useProgram(P_SH.p); G.uniform1i(P_SH.u.uTex, 0); G.enable(G.POLYGON_OFFSET_FILL); G.polygonOffset(1.2, 1.5); G.viewport(0, 0, CN, CN);
      CDIR.forEach(([d, u], i) => { G.bindFramebuffer(G.FRAMEBUFFER, cubes[k].f[i]); G.clear(G.DEPTH_BUFFER_BIT); G.uniformMatrix4fv(P_SH.u.uVP, false, mmul(pr, look(l[0], vadd(l[0], d), u)));
        for (const c of solid) if (c.lamp ?? c.cast) { bindSet(c); G.uniform1f(P_SH.u.uR, c.r ?? .012); G.uniform1f(P_SH.u.uCut, c.cut); G.uniformMatrix4fv(P_SH.u.uG, false, c.g ? m16(c.g) : I16); G.drawElementsInstanced(G.TRIANGLES, c.msh.n, G.UNSIGNED_INT, 0, c.set.n); } }); G.disable(G.POLYGON_OFFSET_FILL); });
    const z = vnorm(vsub(cam.p, cam.t)), ro = cam.roll * Math.PI / 180, x0 = vnorm(vcross([0, 1, 0], z)), y0 = vcross(z, x0), up = vadd(vmul(y0, Math.cos(ro)), vmul(x0, Math.sin(ro)));
    const PJ = persp(cam.fov, W / H, cam.near, cam.far); PJ[8] += jx * 2 / W; PJ[9] += jy * 2 / H; const vp = mmul(PJ, look(cam.p, cam.t, up));
    G.bindFramebuffer(G.FRAMEBUFFER, ms); G.viewport(0, 0, W, H); G.clearColor(...bg, 1); G.clear(G.COLOR_BUFFER_BIT | G.DEPTH_BUFFER_BIT);
    const lights = P => { const U = P.u; G.useProgram(P.p); G.uniform1f(U.uSd, sd); G.uniform1i(U.uFew, few); [[1, G.TEXTURE_2D, sT, "uSh"], [2, G.TEXTURE_2D, sT, "uShz"], [3, G.TEXTURE_CUBE_MAP, cubes[0].t, "uC0"], [4, G.TEXTURE_CUBE_MAP, cubes[1].t, "uC1"]].forEach(([i, k, t, n]) => { G.activeTexture(G.TEXTURE0 + i); G.bindTexture(k, t); G.uniform1i(U[n], i); }); G.bindSampler(2, zSam); G.uniformMatrix4fv(U.uSVP, false, svp);
      G.uniform1i(U.uNL, L.length); if (L.length) { G.uniform4fv(U.uLp, new Float32Array(L.flatMap(l => [...l[0], l[2]]))); G.uniform3fv(U.uLc, new Float32Array(L.flatMap(l => l[1]))); } G.uniform4fv(U.uCk, new Float32Array([0, 1].flatMap(i => L[i] && L[i][3] ? [L[i][3].near, L[i][3].far, L[i][3].bias, L[i][3].fill] : [0, 1, 0, 0])));
      G.uniform3fv(U.uKp, key ? key.p : [0, 0, 0]); G.uniform3fv(U.uKd, key ? vnorm(vsub(key.t, key.p)) : [0, -1, 0]); G.uniform3fv(U.uKc, key ? key.c : [0, 0, 0]); G.uniform3fv(U.uKk, key ? [Math.cos(key.fov * Math.PI / 360), key.soft, key.bias] : [0, 0, 0]); G.uniform2fv(U.uKz, key ? [key.near, key.far] : [.1, 1]); };
    const U = P_MAIN.u; lights(P_MAIN); G.uniformMatrix4fv(U.uVP, false, vp); G.uniform3fv(U.uEye, cam.p); G.uniform1i(U.uTex, 0);
    G.uniform3fv(U.uAt, amb[0]); G.uniform3fv(U.uAb, amb[1]); G.uniform4fv(U.uFog, fogc);
    const run = c => { bindSet(c); G.uniform1f(U.uR, c.r ?? .012); G.uniform1f(U.uCut, c.cut); G.uniform1f(U.uBump, c.bump); G.uniform1f(U.uTri, c.tri || 0); G.uniform1f(U.uAdd, c.blend === "add" ? 1 : 0); G.uniformMatrix4fv(U.uG, false, c.g ? m16(c.g) : I16); G.drawElementsInstanced(G.TRIANGLES, c.msh.n, G.UNSIGNED_INT, 0, c.set.n); };
    solid.forEach(run); G.enable(G.BLEND); G.depthMask(false);
    for (const c of soft) { c.blend === "add" ? G.blendFunc(G.ONE, G.ONE) : G.blendFuncSeparate(G.SRC_ALPHA, G.ONE_MINUS_SRC_ALPHA, G.ZERO, G.ONE); run(c); }
    G.disable(G.BLEND); G.depthMask(true); G.disable(G.DEPTH_TEST);
    G.bindFramebuffer(G.READ_FRAMEBUFFER, ms); G.bindFramebuffer(G.DRAW_FRAMEBUFFER, rF); G.blitFramebuffer(0, 0, W, H, 0, 0, W, H, G.COLOR_BUFFER_BIT, G.NEAREST); G.blitFramebuffer(0, 0, W, H, 0, 0, W, H, G.DEPTH_BUFFER_BIT, G.NEAREST);
    const th = Math.tan(cam.fov * Math.PI / 360), nf = [cam.near, cam.far]; full(P_AO, aF, W, H, [["dp", dT]], { uT: [th * W / H, th, look_.aor ?? .05, look_.ao ?? 2.6], nf, px: [1 / W, 1 / H], uSd: sd, uFew: few });
    const vol = look_.air ?? .005, D_ = look_.airfar ?? 30; G.bindFramebuffer(G.FRAMEBUFFER, vF); if (vol > 0 && (key || L.some(l => l[3]))) { lights(P_AIR); G.viewport(0, 0, W >> 1, H >> 1); G.activeTexture(G.TEXTURE0); G.bindTexture(G.TEXTURE_2D, dT); G.uniform1i(P_AIR.u.dp, 0); const A = P_AIR.u, X = vcross(up, z); G.uniform4fv(A.uT, [th * W / H, th, 0, 0]); G.uniform2fv(A.nf, nf); G.uniform3fv(A.uE, cam.p); G.uniform3fv(A.uX, vnorm(X)); G.uniform3fv(A.uY, vcross(z, vnorm(X))); G.uniform3fv(A.uZ, z); G.uniform2fv(A.uV, [vol, D_]); G.bindVertexArray(nil); G.drawArrays(G.TRIANGLES, 0, 3); } else { G.clearColor(0, 0, 0, 1); G.clear(G.COLOR_BUFFER_BIT); } G.bindSampler(2, null);
    full(P_MIX, xF, W, H, [["a", cT], ["ao", aT_], ["air", vT_], ["dp", dT]], { uT: [0, 0, 0, 0], nf, px: [1 / W, 1 / H], fg: fogc[3] });
    const foc = cam.focus ?? vlen(vsub(cam.p, cam.t)); full(P_DOF, fF, W, H, [["a", xT], ["dp", dT]], { lens: [foc, cam.blur * foc, .016], nf: [cam.near, cam.far], uSd: sd, uFew: few });
    if (en > 1) { G.bindFramebuffer(G.FRAMEBUFFER, sumF); if (!ei) { G.clearColor(0, 0, 0, 0); G.clear(G.COLOR_BUFFER_BIT); } G.enable(G.BLEND); G.blendFunc(G.ONE, G.ONE); full(P_ADD, sumF, W, H, [["a", fT]], { k: 1 / en }); G.disable(G.BLEND); }
  }
  function develop(from, seed) {
    mips.forEach((m, i) => { const s = i ? mips[i - 1] : { a: from, w: W, h: H }; full(P_DOWN, m.fa, m.w, m.h, [["a", s.a]], { px: [1 / s.w, 1 / s.h], th: i ? 0 : look_.th }); });
    for (let i = mips.length - 2; i >= 0; i--) { const m = mips[i], b = mips[i + 1], src = i === mips.length - 2 ? b.a : b.b; full(P_UP, m.fb, m.w, m.h, [["a", src], ["b", m.a]], { px: [1 / b.w, 1 / b.h], w: .9 }); }
    const gd = LOOK, tm = look_.trim || gd.none; full(P_OUT, null, W, H, [["a", from], ["b", mips[0].b]], { bl: look_.bloom * gd.bloom, ex: look_.ex * gd.ex * tm[0], vg: look_.vig * gd.vig, gr: look_.grain * gd.grain, fade: look_.fade, seed, sat: look_.sat * (tm[4] ?? 1), flash: look_.flash, tint: look_.tint.map((v, i) => v * tm[i + 1]), lift: gd.lift, halo: gd.halo, crv: gd.curve, chr: gd.chroma, shd: gd.shadows, hil: gd.highlights, hue: gd.hues });
  }
  const API = { frame: 0, gl, begin, end, expose, develop: seed => develop(sumT, seed), camera, light, keylight, draw, put, text, solid, textWidth, sprite, basisOfCamera: bas, mesh, reshape, grid, quad, box, cube, ball, tube, disc, texture, retex, canvas, white, Set: Set_, font, fonts, look: o => Object.assign(look_, o), get cam() { return cam; } };
  Object.defineProperty(API, "lookNow", { get: () => look_, set: o => { look_ = o; } });
  return API;
})();

// a picture from a file: white until it has loaded, and the film waits for all of them before its first frame. w, h: its size in pixels
const PICTURES = [];
F.picture = src => { const q = { t: F.white, w: 4, h: 3 }, i = new Image(); i.src = src; PICTURES.push(i.decode().then(() => { q.t = F.texture(i); q.w = i.naturalWidth; q.h = i.naturalHeight; }, () => { throw new Error("cannot load " + src); })); return q; };

// ---------------------------------------------------------------- the reel: scenes made of shots, on the narration's clock
// when the voice reaches a character of a line: the narration writes down where each word starts and ends
const spokenAt = (l, k) => { const A = l.at; let i = 0; while (i < A.length - 2 && A[i + 1][0] <= k) i++; const [a, s] = A[i], [b, e] = A[i + 1]; return b > a ? s + (e - s) * clamp((k - a) / (b - a)) : s; };
const REEL = {
  scenes: [], over: document.getElementById("over"),
  scene(id, build) {
    const m = TIMELINE.scenes.find(s => s.id === id); if (!m) throw new Error("no scene " + id);
    const s = { id, start: m.start, end: m.end, dur: m.end - m.start, lines: m.lines, shots: [],
      L: i => m.lines[i].start, E: i => m.lines[i].end,
      W(i, w, nth = 0) { const l = m.lines[i], x = l.say.toLowerCase(); let at = -1; for (let k = 0; k <= nth; k++) at = x.indexOf(w.toLowerCase(), at + 1); if (at < 0) throw new Error(`${id} line ${i}: no "${w}" in "${l.say}"`); return spokenAt(l, at); },
      // a shot runs from a to the next shot's start; draw(t, t - a, share of the shot done)
      shot(a, draw, o = {}) { this.shots.push(Object.assign({ a, draw }, o)); return this; } };
    build(s); s.shots.sort((p, q) => p.a - q.a); s.shots.forEach((q, i) => { q.b = i + 1 < s.shots.length ? s.shots[i + 1].a : s.dur; }); if (s.shots[0].a > 0) s.shots[0].a = 0; this.scenes.push(s);
  },
  // n exposures spread over the half of the frame that the shutter is open. The words on the picture and the grade are those of its middle
  seek(T, n = 1) {
    const s = this.scenes.find(s => T >= s.start && T < s.end) || this.scenes.at(-1), t0 = Math.min(T - s.start, s.dur - 1e-3), q = s.shots.findLast(q => t0 >= q.a) || s.shots[0], fr = x => clamp((x - q.a) / (q.b - q.a)); let look, words, f;
    const at = t => { F.clock = s.start + t; TITLES.clear(); F.after = null; q.draw(t, t - q.a, fr(t)); if (F.after) F.after(); };
    for (let i = 0; i < n; i++) { const t = n > 1 ? clamp(t0 + ((i + .5) / n - .5) * REEL.shutter, q.a, q.b - 1e-3) : t0; at(t);
      if (i === n >> 1) { f = 1; if (q.in) f *= smooth((t0 - q.a) / q.in); if (q.out) f *= smooth((q.b - t0) / q.out); F.look({ fade: f * (q.fade ? q.fade(t0) : 1), trim: LOOK.trims[CUT][`${s.id} ${s.shots.indexOf(q)}`] }); look = F.lookNow; words = TITLES.list; }
      if (n > 1) F.expose(i, n); }
    if (n > 1) { F.lookNow = look; F.develop(Math.floor(T * 24) % 997); } else F.end(Math.floor(T * 24) % 997); TITLES.list = words; TITLES.flush(f); F.clock = T;
  },
  shutter: 1 / 48,
  async ready() {
    const left = TIMELINE.scenes.filter(m => !this.scenes.some(s => s.id === m.id)).map(m => m.id); if (left.length && !PART) throw new Error("scenes not built: " + left);
    await Promise.all(PICTURES);
    this.scenes.sort((a, b) => a.start - b.start); const m = location.hash.match(/t=([\d.]+)/); this.seek(m ? +m[1] : 0); window.READY = true;
  },
};
// the few words that sit on the picture itself: a place, a date, a source. Never a heading over a list.
const TITLES = {
  list: [], clear() { this.list = []; },
  say(html, cls, a = 1, style = "") { if (a > .003) this.list.push(`<div class="${cls}" style="opacity:${a.toFixed(3)};${style}">${html}</div>`); },
  flush(f) { const h = this.list.join(""); if (this.was !== h) { REEL.over.innerHTML = h; this.was = h; } REEL.over.style.opacity = f; },
};
window.seek = (T, n) => REEL.seek(T, n);
