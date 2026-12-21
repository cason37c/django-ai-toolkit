/**
* vue v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/var e,t;let n,l,r,i,o,s,a,f,d,p;function h(e){let t=Object.create(null);for(let n of e.split(","))t[n]=1;return e=>e in t}let g={},v=[],m=()=>{},_=()=>false,y=e=>111===e.charCodeAt(0)&&110===e.charCodeAt(1)&&(e.charCodeAt(2)>122||97>e.charCodeAt(2)),b=e=>e.startsWith("onUpdate:"),S=Object.assign,C=(e,t)=>{let n=e.indexOf(t);n>-1&&e.splice(n,1);},x=Object.prototype.hasOwnProperty,w=(e,t)=>x.call(e,t),k=Array.isArray,T=e=>"function"==typeof e,E=e=>"string"==typeof e,A=e=>"symbol"==typeof e,R=e=>null!==e&&"object"==typeof e,O=e=>(R(e)||T(e))&&T(e.then)&&T(e.catch),N=Object.prototype.toString,P=e=>E(e)&&"NaN"!==e&&"-"!==e[0]&&""+parseInt(e,10)===e,M=h(",key,ref,ref_for,ref_key,onVnodeBeforeMount,onVnodeMounted,onVnodeBeforeUpdate,onVnodeUpdated,onVnodeBeforeUnmount,onVnodeUnmounted"),L=e=>{let t=Object.create(null),n=0;return l=>{let r=t[l];return void 0!==r?r:(++n>1e4&&(t=Object.create(null),n=1),t[l]=e(l))}},I=/-\w/g,j=L(e=>e.replace(I,e=>e.slice(1).toUpperCase())),F=/\B([A-Z])/g,V=L(e=>e.replace(F,"-$1").toLowerCase()),D=L(e=>e.charAt(0).toUpperCase()+e.slice(1)),U=L(e=>e?`on${D(e)}`:""),B=(e,t)=>!Object.is(e,t),$=(e,...t)=>{for(let n=0;n<e.length;n++)e[n](...t);},H=(e,t,n,l=false)=>{Object.defineProperty(e,t,{configurable:true,enumerable:false,writable:l,value:n});},W=e=>{let t=parseFloat(e);return isNaN(t)?e:t},K=e=>{let t=E(e)?Number(e):0/0;return isNaN(t)?e:t},z=()=>n||(n="u">typeof globalThis?globalThis:"u">typeof self?self:"u">typeof window?window:"u">typeof global?global:{}),q=h("Infinity,undefined,NaN,isFinite,isNaN,parseFloat,parseInt,decodeURI,decodeURIComponent,encodeURI,encodeURIComponent,Math,Number,Date,Array,Object,Boolean,String,RegExp,Map,Set,JSON,Intl,BigInt,console,Error,Symbol");function G(e){if(k(e)){let t={};for(let n=0;n<e.length;n++){let l=e[n],r=E(l)?function(e){let t={};return e.replace(Z,e=>e.startsWith("/*")?"":e).split(X).forEach(e=>{if(e){let n=e.split(J);n.length>1&&(t[n[0].trim()]=n[1].trim());}}),t}(l):G(l);if(r)for(let e in r)t[e]=r[e];}return t}if(E(e)||R(e))return e}let X=/;(?![^(]*\))/g,J=/:([^]+)/,Z=/"(?:[^"\\]|\\[^])*"|'(?:[^'\\]|\\[^])*'|\\[^]|\/\*[^]*?\*\//g;function Y(e){let t="";if(E(e))t=e;else if(k(e))for(let n=0;n<e.length;n++){let l=Y(e[n]);l&&(t+=l+" ");}else if(R(e))for(let n in e)e[n]&&(t+=n+" ");return t.trim()}let ee=h("itemscope,allowfullscreen,disablepictureinpicture,disableremoteplayback,formnovalidate,ismap,nomodule,novalidate,playsinline,readonly");function et(e,t,n){if(e.length!==t.length)return  false;let l=true;for(let r=0;l&&r<e.length;r++)l=ei(e[r],t[r],n);return l}function en(e,t,n){if(e.size!==t.size)return  false;let l=Array.from(t),r=new Uint8Array(l.length);for(let t of e){let e=-1;for(let i=0;i<l.length;i++)if(!r[i]&&ei(t,l[i],n)){e=i;break}if(e<0)return  false;r[e]=1;}return  true}function el(e,t,n){let l,r,i,o,s="[object Map]"===(l=e,N.call(l)),a="[object Map]"===(r=t,N.call(r));if(s||a)return !!s&&!!a&&en(e,t,n);s="[object Set]"===(i=e,N.call(i));if(a="[object Set]"===(o=t,N.call(o)),s||a)return !!s&&!!a&&en(e,t,n);if(Object.keys(e).length!==Object.keys(t).length)return  false;for(let l in e){let r=w(e,l),i=w(t,l);if(r&&!i||!r&&i||!ei(e[l],t[l],n))return  false}return es(e)===es(t)}function er(e,t,n,l){n||(n=[new Map,new Map]);let[r,i]=n;if(r.has(e)||i.has(t))return r.get(e)===t&&i.get(t)===e;r.set(e,t),i.set(t,e);let o=l(e,t,n);return r.delete(e),i.delete(t),o}function ei(e,t,n){let l,r;if(e===t)return  true;let i="[object Date]"===(l=e,N.call(l)),o="[object Date]"===(r=t,N.call(r));return i||o?!!i&&!!o&&e.getTime()===t.getTime():(i=A(e),o=A(t),i||o)?e===t:(i=k(e),o=k(t),i||o)?!!i&&!!o&&er(e,t,n,et):(i=R(e),o=R(t),i||o)?!!i&&!!o&&er(e,t,n,el):String(e)===String(t)}function eo(e,t){return e.findIndex(e=>ei(e,t))}function es(e){let t;return null===Object.getPrototypeOf(e)&&null==e[Symbol.toPrimitive]&&"function"!=typeof e.toString&&"function"!=typeof e.valueOf?(t=e,N.call(t)):String(e)}let ea=e=>!!(e&&true===e.__v_isRef),eu=e=>E(e)?e:null==e?"":k(e)||R(e)&&(e.toString===N||!T(e.toString))?ea(e)?eu(e.value):JSON.stringify(e,ec,2):String(e),ec=(e,t)=>{let n;if(ea(t))return ec(e,t.value);if("[object Map]"===(n=t,N.call(n)))return {[`Map(${t.size})`]:[...t.entries()].reduce((e,[t,n],l)=>(e[ef(t,l)+" =>"]=n,e),{})};{let e;if("[object Set]"===(e=t,N.call(e)))return {[`Set(${t.size})`]:[...t.values()].map(e=>ef(e))};else {if(A(t))return ef(t);let e;if(R(t)&&!k(t)&&"[object Object]"!==(e=t,N.call(e)))return String(t)}}return t},ef=(e,t="")=>{var n;return A(e)?`Symbol(${null!=(n=e.description)?n:t})`:e};class ed{constructor(e=false){this.detached=e,this._active=true,this._on=0,this.effects=[],this.cleanups=[],this._isPaused=false,this._warnOnRun=true,this.__v_skip=true,!e&&l&&(l.active?(this.parent=l,this.index=(l.scopes||(l.scopes=[])).push(this)-1):(this._active=false,this._warnOnRun=false));}get active(){return this._active}pause(){if(this._active){let e,t;if(this._isPaused=true,this.scopes){let n=this.scopes.slice();for(e=0,t=n.length;e<t;e++)n[e].pause();}for(e=0,t=this.effects.length;e<t;e++)this.effects[e].pause();}}resume(){if(this._active&&this._isPaused){let e,t;if(this._isPaused=false,this.scopes){let n=this.scopes.slice();for(e=0,t=n.length;e<t;e++)n[e].resume();}let n=this.effects.slice();for(e=0,t=n.length;e<t;e++)n[e].resume();}}run(e){if(this._active){let t=l;try{return l=this,e()}finally{l=t;}}}on(){1==++this._on&&(this.prevScope=l,l=this);}off(){if(this._on>0&&0==--this._on){if(l===this)l=this.prevScope;else {let e=l;for(;e;){if(e.prevScope===this){e.prevScope=this.prevScope;break}e=e.prevScope;}}this.prevScope=void 0;}}stop(e){if(this._active){let t,n;for(this._active=false,t=0,n=this.effects.length;t<n;t++)this.effects[t].stop();for(this.effects.length=0,t=0,n=this.cleanups.length;t<n;t++)this.cleanups[t]();if(this.cleanups.length=0,this.scopes){let e=this.scopes.slice();for(t=0,n=e.length;t<n;t++)e[t].stop(true);this.scopes.length=0;}if(!this.detached&&this.parent&&!e){let e=this.parent.scopes.pop();e&&e!==this&&(this.parent.scopes[this.index]=e,e.index=this.index);}this.parent=void 0;}}}function eh(){return l}function eg(e,t=false){l&&(l.active?l.cleanups.push(e):e());}let ev=new WeakSet;class em{constructor(e){this.fn=e,this.deps=void 0,this.depsTail=void 0,this.flags=5,this.next=void 0,this.cleanup=void 0,this.scheduler=void 0,l&&(l.active?l.effects.push(this):this.flags&=-2);}pause(){this.flags|=64;}resume(){64&this.flags&&(this.flags&=-65,ev.has(this)&&(ev.delete(this),this.trigger()));}notify(){(!(2&this.flags)||32&this.flags)&&(8&this.flags||ey(this));}run(){if(!(1&this.flags))return this.fn();this.flags|=2,eP(this),eS(this);let e=r,t=eA;r=this,eA=true;try{return this.fn()}finally{eC(this),r=e,eA=t,this.flags&=-3;}}stop(){if(1&this.flags){for(let e=this.deps;e;e=e.nextDep)ek(e);this.deps=this.depsTail=void 0,eP(this),this.onStop&&this.onStop(),this.flags&=-2;}}trigger(){64&this.flags?ev.add(this):this.scheduler?this.scheduler():this.runIfDirty();}runIfDirty(){ex(this)&&this.run();}get dirty(){return ex(this)}}let e_=0;function ey(e,t=false){if(e.flags|=8,t){e.next=o,o=e;return}e.next=i,i=e;}function eb(){let e;if(!(--e_>0)){if(o){let e=o;for(o=void 0;e;){let t=e.next;e.next=void 0,e.flags&=-9,e=t;}}for(;i;){let t=i;for(i=void 0;t;){let n=t.next;if(t.next=void 0,t.flags&=-9,1&t.flags)try{t.trigger();}catch(t){e||(e=t);}t=n;}}if(e)throw e}}function eS(e){for(let t=e.deps;t;t=t.nextDep)t.version=-1,t.prevActiveLink=t.dep.activeLink,t.dep.activeLink=t;}function eC(e){let t,n=e.depsTail,l=n;for(;l;){let e=l.prevDep;-1===l.version?(l===n&&(n=e),ek(l),function(e){let{prevDep:t,nextDep:n}=e;t&&(t.nextDep=n,e.prevDep=void 0),n&&(n.prevDep=t,e.nextDep=void 0);}(l)):t=l,l.dep.activeLink=l.prevActiveLink,l.prevActiveLink=void 0,l=e;}e.deps=t,e.depsTail=n;}function ex(e){for(let t=e.deps;t;t=t.nextDep)if(t.dep.version!==t.version||t.dep.computed&&(ew(t.dep.computed)||t.dep.version!==t.version))return  true;return !!e._dirty}function ew(e){if(4&e.flags&&!(16&e.flags)||(e.flags&=-17,e.globalVersion===eM)||(e.globalVersion=eM,!e.isSSR&&128&e.flags&&(!e.deps&&!e._dirty||!ex(e))))return;e.flags|=2;let t=e.dep,n=r,l=eA;r=e,eA=true;try{eS(e);let n=e.fn(e._value);(0===t.version||B(n,e._value))&&(e.flags|=128,e._value=n,t.version++);}catch(e){throw t.version++,e}finally{r=n,eA=l,eC(e),e.flags&=-3;}}function ek(e,t=false){let{dep:n,prevSub:l,nextSub:r}=e;if(l&&(l.nextSub=r,e.prevSub=void 0),r&&(r.prevSub=l,e.nextSub=void 0),n.subs===e&&(n.subs=l,!l&&n.computed)){n.computed.flags&=-5;for(let e=n.computed.deps;e;e=e.nextDep)ek(e,true);}t||--n.sc||!n.map||n.map.delete(n.key);}let eA=true,eR=[];function eO(){eR.push(eA),eA=false;}function eN(){let e=eR.pop();eA=void 0===e||e;}function eP(e){let{cleanup:t}=e;if(e.cleanup=void 0,t){let e=r;r=void 0;try{t();}finally{r=e;}}}let eM=0;class eL{constructor(e,t){this.sub=e,this.dep=t,this.version=t.version,this.nextDep=this.prevDep=this.nextSub=this.prevSub=this.prevActiveLink=void 0;}}class eI{constructor(e){this.computed=e,this.version=0,this.activeLink=void 0,this.subs=void 0,this.map=void 0,this.key=void 0,this.sc=0,this.__v_skip=true;}track(e){if(!r||!eA||r===this.computed)return;let t=this.activeLink;if(void 0===t||t.sub!==r)t=this.activeLink=new eL(r,this),r.deps?(t.prevDep=r.depsTail,r.depsTail.nextDep=t,r.depsTail=t):r.deps=r.depsTail=t,function e(t){if(t.dep.sc++,4&t.sub.flags){let n=t.dep.computed;if(n&&!t.dep.subs){n.flags|=20;for(let t=n.deps;t;t=t.nextDep)e(t);}let l=t.dep.subs;l!==t&&(t.prevSub=l,l&&(l.nextSub=t)),t.dep.subs=t;}}(t);else if(-1===t.version&&(t.version=this.version,t.nextDep)){let e=t.nextDep;e.prevDep=t.prevDep,t.prevDep&&(t.prevDep.nextDep=e),t.prevDep=r.depsTail,t.nextDep=void 0,r.depsTail.nextDep=t,r.depsTail=t,r.deps===t&&(r.deps=e);}return t}trigger(e){this.version++,eM++,this.notify(e);}notify(e){e_++;try{for(let e=this.subs;e;e=e.prevSub)e.sub.notify()&&e.sub.dep.notify();}finally{eb();}}}let ej=new WeakMap,eF=Symbol(""),eV=Symbol(""),eD=Symbol("");function eU(e,t,n){if(eA&&r){let t=ej.get(e);t||ej.set(e,t=new Map);let l=t.get(n);l||(t.set(n,l=new eI),l.map=t,l.key=n),l.track();}}function eB(e,t,n,l,r,i){let o=ej.get(e);if(!o)return void eM++;let s=e=>{e&&e.trigger();};if(e_++,"clear"===t)o.forEach(s);else {let r=k(e),i=r&&P(n);if(r&&"length"===n){let e=Number(l);o.forEach((t,n)=>{("length"===n||n===eD||!A(n)&&n>=e)&&s(t);});}else switch((void 0!==n||o.has(void 0))&&s(o.get(n)),i&&s(o.get(eD)),t){case "add":if(r)i&&s(o.get("length"));else {let t;s(o.get(eF));"[object Map]"===(t=e,N.call(t))&&s(o.get(eV));}break;case "delete":if(!r){let t;s(o.get(eF));"[object Map]"===(t=e,N.call(t))&&s(o.get(eV));}break;case "set":let a;"[object Map]"===(a=e,N.call(a))&&s(o.get(eF));}}eb();}function e$(e){let t=tb(e);return t===e||(eU(t,"iterate",eD),t_(e))?t:tm(e)?tv(e)?t.map(e=>tx(tC(e))):t.map(tx):t.map(tC)}function eH(e){return eU(e=tb(e),"iterate",eD),e}let eW=e=>tx(tC(e));function eK(e){return tm(e)?tv(e)?eW:tx:tC}let ez={__proto__:null,[Symbol.iterator](){return eq(this,Symbol.iterator,eK(this))},concat(...e){return e$(this).concat(...e.map(e=>k(e)?e$(e):e))},entries(){let e=eK(this);return eq(this,"entries",t=>(t[1]=e(t[1]),t))},every(e,t){return eJ(this,"every",e,t,void 0,arguments)},filter(e,t){return eJ(this,"filter",e,t,e=>e.map(eK(this)),arguments)},find(e,t){return eJ(this,"find",e,t,e=>eK(this)(e),arguments)},findIndex(e,t){return eJ(this,"findIndex",e,t,void 0,arguments)},findLast(e,t){return eJ(this,"findLast",e,t,e=>eK(this)(e),arguments)},findLastIndex(e,t){return eJ(this,"findLastIndex",e,t,void 0,arguments)},forEach(e,t){return eJ(this,"forEach",e,t,void 0,arguments)},includes(...e){return eY(this,"includes",e)},indexOf(...e){return eY(this,"indexOf",e)},join(e){return e$(this).join(e)},lastIndexOf(...e){return eY(this,"lastIndexOf",e)},map(e,t){return eJ(this,"map",e,t,void 0,arguments)},pop(){return eQ(this,"pop")},push(...e){return eQ(this,"push",e)},reduce(e,...t){return eZ(this,"reduce",e,t)},reduceRight(e,...t){return eZ(this,"reduceRight",e,t)},shift(){return eQ(this,"shift")},some(e,t){return eJ(this,"some",e,t,void 0,arguments)},splice(...e){return eQ(this,"splice",e)},toReversed(){return e$(this).toReversed()},toSorted(e){return e$(this).toSorted(e)},toSpliced(...e){return e$(this).toSpliced(...e)},unshift(...e){return eQ(this,"unshift",e)},values(){return eq(this,"values",eK(this))}};function eq(e,t,n){let l=eH(e),r=l[t],i=r.call(l);if(l!==e&&!t_(e)){if("Array Iterator"===i[Symbol.toStringTag]){let e=Object.create(Object.getPrototypeOf(i));return e.next=()=>eG(i.next(),n),r!==eX[t]&&Object.defineProperties(e,{return:{get(){let e=i.return;return "function"==typeof e?e.bind(i):e}},throw:{get(){let e=i.throw;return "function"==typeof e?e.bind(i):e}}}),e}i._next=i.next,i.next=()=>eG(i._next(),n);}return i}function eG(e,t){return e.done||(e.value=t(e.value)),e}let eX=Array.prototype;function eJ(e,t,n,l,r,i){let o=eH(e),s=o!==e&&!t_(e),a=o[t];if(a!==eX[t]){let t=a.apply(e,i);return s?tC(t):t}let u=n;if(o!==e)if(s){let t=eK(e);u=function(l,r){return n.call(this,t(l),r,e)};}else n.length>2&&(u=function(t,l){return n.call(this,t,l,e)});let c=a.call(o,u,l);return s&&r?r(c):c}function eZ(e,t,n,l){let r=eH(e),i=r!==e&&!t_(e),o=n,s=false;if(r!==e)if(i){let t=eK(e);s=0===l.length,o=function(l,r,i){return s&&(s=false,l=t(l)),n.call(this,l,t(r),i,e)};}else n.length>3&&(o=function(t,l,r){return n.call(this,t,l,r,e)});let a=r[t](o,...l);return s?eK(e)(a):a}function eY(e,t,n){let l=tb(e);eU(l,"iterate",eD);let r=l[t](...n);return (-1===r||false===r)&&ty(n[0])?(n[0]=tb(n[0]),l[t](...n)):r}function eQ(e,t,n=[]){eO(),e_++;let l=tb(e)[t].apply(e,n);return eb(),eN(),l}let e0=h("__proto__,__v_isRef,__isVue"),e1=new Set((((Object.getOwnPropertyNames(Symbol)).filter(e=>"arguments"!==e&&"caller"!==e)).map(e=>Symbol[e])).filter(A));function e2(e){A(e)||(e=String(e));let t=tb(this);return eU(t,"has",e),t.hasOwnProperty(e)}class e6{constructor(e=false,t=false){this._isReadonly=e,this._isShallow=t;}get(e,t,n){if("__v_skip"===t)return e.__v_skip;let l=this._isReadonly,r=this._isShallow;if("__v_isReactive"===t)return !l;if("__v_isReadonly"===t)return l;if("__v_isShallow"===t)return r;if("__v_raw"===t)return n===(l?r?tc:tu:r?ta:ts).get(e)||Object.getPrototypeOf(e)===Object.getPrototypeOf(n)?e:void 0;let i=k(e);if(!l){let e;if(i&&(e=ez[t]))return e;if("hasOwnProperty"===t)return e2}let o=Reflect.get(e,t,tw(e)?e:n);if((A(t)?e1.has(t):e0(t))||(l||eU(e,"get",t),r))return o;if(tw(o)){let e=i&&P(t)?o:o.value;return l&&R(e)?tp(e):e}return R(o)?l?tp(o):tf(o):o}}class e8 extends e6{constructor(e=false){super(false,e);}set(e,t,n,l){let r=e[t],i=k(e)&&P(t);if(!this._isShallow){let e=tm(r);if(t_(n)||tm(n)||(r=tb(r),n=tb(n)),!i&&tw(r)&&!tw(n))if(e)return  true;else return r.value=n,true}let o=i?Number(t)<e.length:w(e,t),s=Reflect.set(e,t,n,tw(e)?e:l);return e===tb(l)&&s&&(o?B(n,r)&&eB(e,"set",t,n):eB(e,"add",t,n)),s}deleteProperty(e,t){let n=w(e,t);e[t];let l=Reflect.deleteProperty(e,t);return l&&n&&eB(e,"delete",t,void 0),l}has(e,t){let n=Reflect.has(e,t);return A(t)&&e1.has(t)||eU(e,"has",t),n}ownKeys(e){return eU(e,"iterate",k(e)?"length":eF),Reflect.ownKeys(e)}}class e4 extends e6{constructor(e=false){super(true,e);}set(e,t){return  true}deleteProperty(e,t){return  true}}let e3=new e8,e5=new e4,e9=new e8(true);new e4(true);let te=e=>e;function tt(e){return function(){return "delete"!==e&&("clear"===e?void 0:this)}}function tn(e,t){let n,l=(S(n={get(n){let l=this.__v_raw,r=tb(l),i=tb(n);e||(B(n,i)&&eU(r,"get",n),eU(r,"get",i));let{has:o}=Reflect.getPrototypeOf(r),s=t?te:e?tx:tC;return o.call(r,n)?s(l.get(n)):o.call(r,i)?s(l.get(i)):void(l!==r&&l.get(n))},get size(){let t=this.__v_raw;return e||eU(tb(t),"iterate",eF),t.size},has(t){let n=this.__v_raw,l=tb(n),r=tb(t);return e||(B(t,r)&&eU(l,"has",t),eU(l,"has",r)),t===r?n.has(t):n.has(t)||n.has(r)},forEach(n,l){let r=this,i=r.__v_raw,o=tb(i),s=t?te:e?tx:tC;return e||eU(o,"iterate",eF),i.forEach((e,t)=>n.call(l,s(e),s(t),r))}},e?{add:tt("add"),set:tt("set"),delete:tt("delete"),clear:tt("clear")}:{add(e){let n=tb(this),l=Reflect.getPrototypeOf(n),r=tb(e),i=t||t_(e)||tm(e)?e:r;return l.has.call(n,i)||B(e,i)&&l.has.call(n,e)||B(r,i)&&l.has.call(n,r)||(n.add(i),eB(n,"add",i,i)),this},set(e,n){t||t_(n)||tm(n)||(n=tb(n));let l=tb(this),{has:r,get:i}=Reflect.getPrototypeOf(l),o=r.call(l,e);o||(e=tb(e),o=r.call(l,e));let s=i.call(l,e);return l.set(e,n),o?B(n,s)&&eB(l,"set",e,n):eB(l,"add",e,n),this},delete(e){let t=tb(this),{has:n,get:l}=Reflect.getPrototypeOf(t),r=n.call(t,e);r||(e=tb(e),r=n.call(t,e)),l&&l.call(t,e);let i=t.delete(e);return r&&eB(t,"delete",e,void 0),i},clear(){let e=tb(this),t=0!==e.size,n=e.clear();return t&&eB(e,"clear",void 0,void 0),n}}),["keys","values","entries",Symbol.iterator].forEach(l=>{n[l]=function(...n){let r,i=this.__v_raw,o=tb(i),s="[object Map]"===(r=o,N.call(r)),a="entries"===l||l===Symbol.iterator&&s,u=i[l](...n),c=t?te:e?tx:tC;return e||eU(o,"iterate","keys"===l&&s?eV:eF),S(Object.create(u),{next(){let{value:e,done:t}=u.next();return t?{value:e,done:t}:{value:a?[c(e[0]),c(e[1])]:c(e),done:t}}})};}),n);return (n,r,i)=>"__v_isReactive"===r?!e:"__v_isReadonly"===r?e:"__v_isShallow"===r?t:"__v_raw"===r?n:Reflect.get(w(l,r)&&r in n?l:n,r,i)}let tl={get:tn(false,false)},tr={get:tn(false,true)},ti={get:tn(true,false)};({get:tn(true,true)});let ts=new WeakMap,ta=new WeakMap,tu=new WeakMap,tc=new WeakMap;function tf(e){return tm(e)?e:tg(e,false,e3,tl,ts)}function td(e){return tg(e,false,e9,tr,ta)}function tp(e){return tg(e,true,e5,ti,tu)}function tg(e,t,n,l,r){let i;if(!R(e)||e.__v_raw&&!(t&&e.__v_isReactive)||e.__v_skip||!Object.isExtensible(e))return e;let o=r.get(e);if(o)return o;let s=function(e){switch(e){case "Object":case "Array":return 1;case "Map":case "Set":case "WeakMap":case "WeakSet":return 2;default:return 0}}((i=e,N.call(i)).slice(8,-1));if(0===s)return e;let a=new Proxy(e,2===s?l:n);return r.set(e,a),a}function tv(e){return tm(e)?tv(e.__v_raw):!!(e&&e.__v_isReactive)}function tm(e){return !!(e&&e.__v_isReadonly)}function t_(e){return !!(e&&e.__v_isShallow)}function ty(e){return !!e&&!!e.__v_raw}function tb(e){let t=e&&e.__v_raw;return t?tb(t):e}function tS(e){return !w(e,"__v_skip")&&Object.isExtensible(e)&&H(e,"__v_skip",true),e}let tC=e=>R(e)?tf(e):e,tx=e=>R(e)?tp(e):e;function tw(e){return !!e&&true===e.__v_isRef}function tk(e){return tE(e,false)}function tE(e,t){return tw(e)?e:new tA(e,t)}class tA{constructor(e,t){this.dep=new eI,this.__v_isRef=true,this.__v_isShallow=false,this._rawValue=t?e:tb(e),this._value=t?e:tC(e),this.__v_isShallow=t;}get value(){return this.dep.track(),this._value}set value(e){let t=this._rawValue,n=this.__v_isShallow||t_(e)||tm(e);B(e=n?e:tb(e),t)&&(this._rawValue=e,this._value=n?e:tC(e),this.dep.trigger());}}function tO(e){return tw(e)?e.value:e}let tP={get:(e,t,n)=>"__v_raw"===t?e:tO(Reflect.get(e,t,n)),set:(e,t,n,l)=>{let r=e[t];return tw(r)&&!tw(n)?(r.value=n,true):Reflect.set(e,t,n,l)}};function tM(e){return tv(e)?e:new Proxy(e,tP)}class tU{constructor(e,t,n){this.fn=e,this.setter=t,this._value=void 0,this.dep=new eI(this),this.__v_isRef=true,this.deps=void 0,this.depsTail=void 0,this.flags=16,this.globalVersion=eM-1,this.next=void 0,this.effect=this,this.__v_isReadonly=!t,this.isSSR=n;}notify(){if(this.flags|=16,!(8&this.flags)&&r!==this)return ey(this,true),true}get value(){let e=this.dep.track();return ew(this),e&&(e.version=this.dep.version),this._value}set value(e){this.setter&&this.setter(e);}}let tH={},tW=new WeakMap;function tz(e,t=false,n=d){if(n){let t=tW.get(n);t||tW.set(n,t=[]),t.push(e);}}function tq(e,t=1/0,n){if(t<=0||!R(e)||e.__v_skip||((n=n||new Map).get(e)||0)>=t)return e;if(n.set(e,t),t--,tw(e))tq(e.value,t,n);else if(k(e))if(!tv(e)||tm(e)||t_(e))for(let l=0;l<e.length;l++)tq(e[l],t,n);else {let l=tb(e);eU(l,"iterate",eD);for(let e=0;e<l.length;e++){let r=l[e];tq(tw(r)?r:tC(r),t,n);}}else {let l,r;if("[object Set]"===(l=e,N.call(l))||"[object Map]"===(r=e,N.call(r)))e.forEach(e=>{tq(e,t,n);});else {let l;if("[object Object]"===(l=e,N.call(l))){for(let l in e)tq(e[l],t,n);let l=tb(e);for(let r of Object.getOwnPropertySymbols(l))Object.prototype.propertyIsEnumerable.call(l,r)&&tq(e[r],t,n);}}}return e}function tJ(e,t,n,l){try{return l?e(...l):e()}catch(e){tY(e,t,n);}}function tZ(e,t,n,l){if(T(e)){let r=tJ(e,t,n,l);return r&&O(r)&&r.catch(e=>{tY(e,t,n,void 0,true);}),r}if(k(e)){let r=[];for(let i=0;i<e.length;i++)r.push(tZ(e[i],t,n,l));return r}}function tY(e,t,n,l=true,r=false){t?t.vnode:null;let {errorHandler:o,throwUnhandledErrorInProduction:s}=t&&t.appContext.config||g;if(t){let l=t.parent,i=t.proxy,s=`https://vuejs.org/error-reference/#runtime-${n}`;for(;l;){let t=l.ec;if(t&&!l.isUnmounted&&(!r||l.scope.active)){for(let n=0;n<t.length;n++)if(false===t[n](e,i,s))return}l=l.parent;}if(o){eO(),tJ(o,null,10,[e,i,s]),eN();return}}!function(e,t=true,n=false){if(n)throw e;console.error(e);}(e,l,s);}let tQ=[],t0=-1,t1=[],t2=null,t6=0,t8=Promise.resolve(),t4=null;function t3(e){let t=t4||t8;return e?t.then(this?e.bind(this):e):t}function t5(e){if(!(1&e.flags)){let t=nl(e),n=tQ[tQ.length-1];!n||!(2&e.flags)&&t>=nl(n)?tQ.push(e):tQ.splice(function(e){let t=t0+1,n=tQ.length;for(;t<n;){let l=t+n>>>1,r=tQ[l],i=nl(r);i<e||i===e&&2&r.flags?t=l+1:n=l;}return t}(t),0,e),e.flags|=1,t9();}}function t9(){t4||(t4=t8.then(function e(t){try{for(t0=0;t0<tQ.length;t0++){let e=tQ[t0];e&&!(8&e.flags)&&(4&e.flags&&(e.flags&=-2),tJ(e,e.i,e.i?15:14),4&e.flags||(e.flags&=-2));}}finally{for(;t0<tQ.length;t0++){let e=tQ[t0];e&&(e.flags&=-2);}t0=-1,tQ.length=0,nt(),t4=null,(tQ.length||t1.length)&&e();}}));}function t7(e){if(k(e))for(let t=0;t<e.length;t++)t1.push(e[t]);else t2&&-1===e.id?t2.splice(t6+1,0,e):1&e.flags||(t1.push(e),e.flags|=1);t9();}function ne(e,t,n,l=t0+1){for(;l<tQ.length;l++){let n=tQ[l];if(n&&2&n.flags){if(e&&n.id!==e.uid||void 0!==t&&!(n.id>=t))continue;tQ.splice(l,1),l=e?l-1:t0,4&n.flags&&(n.flags&=-2),n(),4&n.flags||(n.flags&=-2);}}}function nt(e,t,n=0){if(t1.length){let e=t1,l=0;if(t){e=[];for(let r=0;r<t1.length;r++){let i=t1[r];(void 0!==i.i?!i.i||i.i.uid<n:t.has(i))?t1[l++]=i:e.push(i);}}let r=[...new Set(e)].sort((e,t)=>nl(e)-nl(t));if(t1.length=l,t2){for(let e=0;e<r.length;e++)t2.push(r[e]);return}for(t2=r,t6=0;t6<t2.length;t6++){let e=t2[t6];4&e.flags&&(e.flags&=-2),8&e.flags||e(),e.flags&=-2;}t2=null,t6=0;}}let nn=false,nl=e=>null==e.id?2&e.flags?-1:1/0:e.id,nr=null,ni=null;function no(e){let t=nr;return nr=e,ni=e&&e.type.__scopeId||null,t}function nc(e,t=nr,n){if(!t||e._n)return e;let l=(...n)=>{let r;l._d&&ir(-1);let i=no(t),o=r9.length;try{r=e(...n);}finally{for(let e=r9.length;e>o;e--)it();no(i),l._d&&ir(1);}return r};return l._n=true,l._c=true,l._d=true,l}function nf(e,t){if(null===nr)return e;let n=iH(nr),l=e.dirs||(e.dirs=[]);for(let e=0;e<t.length;e++){let[r,i,o,s=g]=t[e];r&&(T(r)&&(r={mounted:r,updated:r}),r.deep&&tq(i),l.push({dir:r,instance:n,value:i,oldValue:void 0,arg:o,modifiers:s}));}return e}function nd(e,t,n,l){let r=e;if("beforeMount"===l)e._mount=e;else if("beforeUpdate"===l){let n=t&&t._mount;n&&(n._latest=e,e._mount=n);}else if("mounted"===l){let t=e._latest;e._mount=e._latest=void 0,t&&(r=t,t._mount=void 0);}let i=r.dirs,o=t&&t.dirs;for(let s=0;s<i.length;s++){let a=i[s];o?a.oldValue=o[s].value:"mounted"===l&&void 0!==a.oldValue&&(a=S({},a,{oldValue:void 0}));let u=a.dir[l];u&&(eO(),tZ(u,n,8,[e.el,a,r,t]),eN());}}function np(e,t){if(iR){let n=iR.provides,l=iR.parent&&iR.parent.provides;l===n&&(n=iR.provides=Object.create(l)),n[e]=t;}}function nh(e,t,n=false){let l=iO();if(l||rd){let r=rd?rd._context.provides:l?null==l.parent||l.ce?l.vnode.appContext&&l.vnode.appContext.provides:l.parent.provides:void 0;if(r&&e in r)return r[e];if(arguments.length>1)return n&&T(t)?t.call(l&&l.proxy):t}}let nv=Symbol.for("v-scx"),nm=()=>nh(nv);function nS(e,t,n){return nC(e,t,n)}function nC(e,t,n=g){let l,r,{immediate:i,flush:o}=n,s=S({},n),a=t&&i||!t&&"post"!==o;if(iL){if("sync"===o){let e=nm();l=e.__watcherHandles||(e.__watcherHandles=[]);}else if(!a){let e=()=>{};return e.stop=m,e.resume=m,e.pause=m,e}}let u=iR;if(u&&eh()!==u.scope)if(u.scope.active){let e=u.scope.run(()=>new ed);e.run(()=>eg(()=>Promise.resolve().then(()=>{u=null,r&&(r.i=null);}))),s.onStop=()=>e.stop();}else u=null;s.call=(e,t,n)=>tZ(e,u,t,n);let c=false;"post"===o?s.scheduler=e=>{e.i=u,rF(e,u&&u.suspense);}:"sync"!==o&&(c=true,s.scheduler=(e,t)=>{t?e():t5(e);}),s.augmentJob=e=>{r=e,t&&(e.flags|=4),c&&(e.flags|=2,u&&(e.id=u.uid,e.i=u));};let f=function(e,t,n=g){let l,r,i,o,{immediate:s,deep:a,once:u,scheduler:c,augmentJob:f,call:p,onStop:h}=n,v=e=>a?e:t_(e)||false===a||0===a?tq(e,1):tq(e),_=false,y=false;if(tw(e)?(r=()=>e.value,_=t_(e)):tv(e)?(r=()=>v(e),_=true):k(e)?(y=true,_=e.some(e=>tv(e)||t_(e)),r=()=>e.map(e=>tw(e)?e.value:tv(e)?v(e):T(e)?p?p(e,2):e():void 0)):r=T(e)?t?p?()=>p(e,2):e:()=>{if(i){eO();try{i();}finally{eN();}}let t=d;d=l;try{return p?p(e,3,[o]):e(o)}finally{d=t;}}:m,t&&a){let e=r,t=true===a?1/0:a;r=()=>tq(e(),y?t+1:t);}let b=eh(),S=()=>{l.stop(),b&&b.active&&C(b.effects,l);},x=false;if(u&&t){let e=t;t=(...t)=>{x=true;try{return e(...t)}finally{S();}};}let w=y?Array(e.length).fill(tH):tH,E=e=>{if(!x&&1&l.flags&&(l.dirty||e))if(t){let n=l.run();if(e||a||_||(y?n.some((e,t)=>B(e,w[t])):B(n,w))){let e=d;eO();try{i&&i(),d=l;let e=[n,w===tH?void 0:y&&w[0]===tH?[]:w,o];w=n,p?p(t,3,e):t(...e);}finally{d=e,eN();}}}else l.run();};return f&&f(E),(l=new em(r)).scheduler=c?()=>c(E,false):E,o=e=>tz(e,false,l),i=l.onStop=()=>{let e=tW.get(l);if(e){if(p)p(e,4);else for(let t of e)t();tW.delete(l);}},h&&(l.onStop=()=>{i(),h();}),t?s?E(true):w=l.run():c?c(E.bind(null,true),true):l.run(),S.pause=l.pause.bind(l),S.resume=l.resume.bind(l),S.stop=S,S}(e,t,s);return iL&&(l?l.push(f):a&&f()),f}function nx(e,t,n){let l,r=this.proxy,i=E(e)?e.includes(".")?nw(r,e):()=>r[e]:e.bind(r,r);T(t)?l=t:(l=t.handler,n=t);let o=iN(this),s=nC(i,l.bind(r),n);return o(),s}function nw(e,t){let n=t.split(".");return ()=>{let t=e;for(let e=0;e<n.length&&t;e++)t=t[n[e]];return t}}let nT=Symbol("_vte");let nI=Symbol("_leaveCb"),nj=Symbol("_enterCb");function nF(){let e={isMounted:false,isLeaving:false,isUnmounting:false,leavingVNodes:new Map};return lx(()=>{e.isMounted=true;}),lT(()=>{e.isUnmounting=true;}),e}let nV=[Function,Array],nD={mode:String,appear:Boolean,persisted:Boolean,onBeforeEnter:nV,onEnter:nV,onAfterEnter:nV,onEnterCancelled:nV,onBeforeLeave:nV,onLeave:nV,onAfterLeave:nV,onLeaveCancelled:nV,onBeforeAppear:nV,onAppear:nV,onAfterAppear:nV,onAppearCancelled:nV};function nU(e){let t=e[0];if(e.length>1){for(let n of e)if(n.type!==r3){t=n;break}}return t}let nB={name:"BaseTransition",props:nD,setup(e,{slots:t}){let n=iO(),l=nF();return ()=>{let r=t.default&&nq(t.default(),true),i=r&&r.length?nU(r):n.subTree?ib():void 0;if(!i)return;let o=tb(e),{mode:s}=o;if(l.isLeaving)return nW(i);let a=nK(i);if(!a)return nW(i);let u=nH(a,o,l,n);a.type!==r3&&nz(a,u);let c=n.subTree&&nK(n.subTree);if(c&&c.type!==r3&&!iu(c,a)&&nG(n.subTree)){let e=nH(c,o,l,n);if(nz(c,e),"out-in"===s&&a.type!==r3)return l.isLeaving=true,e.afterLeave=()=>{if(l.isLeaving=false,!(8&n.job.flags))if(2&n.effect.flags){let e=()=>{8&n.job.flags||n.update();};e.i=n,t5(e);}else n.update();delete e.afterLeave,c=void 0;},nW(i);"in-out"===s&&a.type!==r3?e.delayLeave=(t,n,r)=>{n$(l,c)[String(c.key)]=c,t[nI]=()=>{n(),t[nI]=void 0,delete u.delayedLeave,delete e.delayLeave,c=void 0;},u.delayedLeave=()=>{r(),delete u.delayedLeave,delete e.delayLeave,c=void 0;};}:c=void 0;}else c&&(c=void 0);return i}}};function n$(e,t){let{leavingVNodes:n}=e,l=n.get(t.type);return l||(l=Object.create(null),n.set(t.type,l)),l}function nH(e,t,n,l){let{appear:r,mode:i,persisted:o=false,onBeforeEnter:s,onEnter:a,onAfterEnter:u,onEnterCancelled:c,onBeforeLeave:f,onLeave:d,onAfterLeave:p,onLeaveCancelled:h,onBeforeAppear:g,onAppear:v,onAfterAppear:m,onAppearCancelled:_}=t,y=String(e.key),b=n$(n,e),S=(e,t)=>{e&&tZ(e,l,9,t);},C=(e,t)=>{let n=t[1];S(e,t),k(e)?e.every(e=>e.length<=1)&&n():e.length<=1&&n();},x={mode:i,persisted:o,beforeEnter(t){let l=s;if(!n.isMounted)if(!r)return;else l=g||s;t[nI]&&t[nI](true);let i=b[y];if(i&&iu(e,i)){let e=i.el[nI];if(!e){let t=nG(i);e=t&&t.el[nI];}e&&e();}S(l,[t]);},enter(e){if(e[nI]){x.delayedLeave&&x.delayedLeave();return}let t=a,l=u,i=c;if(!n.isMounted)if(!r)return;else t=v||a,l=m||u,i=_||c;let o=false;e[nj]=t=>{o||(o=true,t?S(i,[e]):S(l,[e]),x.delayedLeave&&x.delayedLeave(),e[nj]=void 0);};let s=e[nj].bind(null,false);t?C(t,[e,s]):s();},leave(t,l){let r=String(e.key);if(t[nj]&&t[nj](true),n.isUnmounting)return l();S(f,[t]);let i=false;t[nI]=n=>{i||(i=true,l(),n?S(h,[t]):S(p,[t]),t[nI]=void 0,b[r]===e&&delete b[r]);};let o=t[nI].bind(null,false);b[r]=e,d?C(d,[t,o]):o();},clone(e){let r=nH(e,t,n,l);return r.afterLeave=()=>{x.afterLeave&&x.afterLeave();},r.delayLeave=(e,t,n)=>{x.delayLeave?x.delayLeave(e,t,n):n();},r.delayedLeave=()=>{x.delayedLeave&&x.delayedLeave();},r}};return x}function nW(e){if(ld(e))return (e=im(e)).children=null,e}function nK(e){if(!ld(e))return e.type.__isTeleport&&e.children?nU(e.children):e;if(e.component)return e.component.subTree;let{shapeFlag:t,children:n}=e;if(n){if(16&t)return n[0];if(32&t&&T(n.default))return n.default()}}function nz(e,t){if(6&e.shapeFlag&&e.component){e.transition=t;let n=e.component.subTree;nz(n.type.__isTeleport&&nK(n)||n,t);}else if(128&e.shapeFlag){let n=e.suspense;if(n){let e=n.isHydrating?n.pendingBranch:n.activeBranch;e&&nz(e,t.clone(e));}else e.ssContent.transition=t.clone(e.ssContent),e.ssFallback.transition=t.clone(e.ssFallback);}else if(e.transition=t,e.type===r8&&k(e.children)){let n=ry(e.children,false);n&&nz(n,t);}}function nq(e,t=false,n){let l=[],r=0;for(let i=0;i<e.length;i++){let o=e[i],s=null==n?o.key:String(n)+String(null!=o.key?o.key:i);o.type===r8?(128&o.patchFlag&&r++,l=l.concat(nq(o.children,t,s))):(t||o.type!==r3)&&l.push(null!=s?im(o,{key:s}):o);}if(r>1)for(let e=0;e<l.length;e++)l[e].patchFlag=-2;return l}function nG(e){if(e.component)return nG(e.component.subTree);if(e.type===r8){let t=k(e.children)&&ry(e.children,false);return t?nG(t):void 0}if(e.type!==r3)return e}function nZ(e){e.ids=[e.ids[0]+e.ids[2]+++"-",0,0];}function nQ(e,t){let n;return !!((n=Object.getOwnPropertyDescriptor(e,t))&&!n.configurable)}let n0=new WeakMap;function n1(e,t,n,l,r=false){if(k(e))return void e.forEach((e,i)=>n1(e,t&&(k(t)?t[i]:t),n,l,r));if(lu(l)&&!r){512&l.shapeFlag&&l.type.__asyncResolved&&l.component.subTree.component&&n1(e,t,n,l.component.subTree);return}let i=4&l.shapeFlag?iH(l.component):l.el,o=r?null:i,{i:s,r:a}=e,u=t&&t.r,c=s.refs===g?s.refs={}:s.refs,f=s.setupState,d=tb(f),p=f===g?_:e=>!nQ(c,e)&&w(d,e),h=(e,t)=>!(t&&nQ(c,t));if(null!=u&&u!==a&&(n2(t),E(u)?(c[u]=null,p(u)&&(f[u]=null)):tw(u)&&(h(u,t.k)&&(u.value=null),t.k&&(c[t.k]=null))),T(a))tJ(a,s,12,[o,c]);else {let t=E(a),l=tw(a);if(t||l){let s=()=>{if(e.f){let n=t?p(a)?f[a]:c[a]:h()||!e.k?a.value:c[e.k];if(r)k(n)&&C(n,i);else if(k(n))n.includes(i)||n.push(i);else if(t)c[a]=[i],p(a)&&(f[a]=c[a]);else {let t=[i];h(a,e.k)&&(a.value=t),e.k&&(c[e.k]=t);}}else t?(c[a]=o,p(a)&&(f[a]=o)):l&&(h(a,e.k)&&(a.value=o),e.k&&(c[e.k]=o));};if(o){let t=()=>{s(),n0.delete(e);};t.id=-1,n0.set(e,t),rF(t,n);}else n2(e),s();}}}function n2(e){let t=n0.get(e);t&&(t.flags|=8,n0.delete(e));}z().requestIdleCallback||(e=>setTimeout(e,1));z().cancelIdleCallback||(e=>clearTimeout(e));let lu=e=>!!e.type.__asyncLoader;let ld=e=>e.type.__isKeepAlive;function lg(e,t){lm(e,"a",t);}function lv(e,t){lm(e,"da",t);}function lm(e,t,n=iR){let l=e.__wdc||(e.__wdc=()=>{let t=n;for(;t;){if(t.isDeactivated)return;t=t.parent;}return e()});if(lb(t,l,n),n){let e=n.parent;for(;e&&e.parent;)ld(e.parent.vnode)&&function(e,t,n,l){let r=lb(t,e,l,true);lb("um",()=>C(l[t],r),n).flags=16;}(l,t,n,e),e=e.parent;}}function lb(e,t,n=iR,l=false){if(n){let r=n[e]||(n[e]=[]),i=t.__weh||(t.__weh=(...l)=>{eO();let r=iN(n),i=tZ(t,n,e,l);return r(),eN(),i});return l?r.unshift(i):r.push(i),i}}let lS=e=>(t,n=iR)=>{iL&&"sp"!==e||lb(e,(...e)=>t(...e),n);},lC=lS("bm"),lx=lS("m"),lw=lS("bu"),lk=lS("u"),lT=lS("bum"),lE=lS("um"),lA=lS("sp"),lR=lS("rtg"),lO=lS("rtc");function lN(e,t=iR){lb("ec",e,t);}let lP="components";let lL=Symbol.for("v-ndc");function lI(e){return E(e)?lF(lP,e,false)||e:e||lL}function lF(e,t,n=true,l=false){let r=nr||iR;if(r){let n=r.type;{let e=iW(n,false);if(e&&(e===t||e===j(t)||e===D(j(t))))return n}let i=lV(r[e]||n[e],t)||lV(r.appContext[e],t);return !i&&l?n:i}}function lV(e,t){return e&&(e[t]||e[j(t)]||e[D(j(t))])}function lD(e,t,n,l){let r,i=n,o=k(e);if(o||E(e)){let n=o&&tv(e),l=false,s=false;n&&(l=!t_(e),s=tm(e),e=eH(e)),r=Array(e.length);for(let n=0,o=e.length;n<o;n++)r[n]=t(l?s?tx(tC(e[n])):tC(e[n]):e[n],n,void 0,i);}else if("number"==typeof e)if(!Number.isInteger(e)||e<0)r=[];else {r=Array(e);for(let n=0;n<e;n++)r[n]=t(n+1,n,void 0,i);}else if(R(e))if(e[Symbol.iterator])r=Array.from(e,(e,n)=>t(e,n,void 0,i));else {let n=Object.keys(e);r=Array(n.length);for(let l=0,o=n.length;l<o;l++){let o=n[l];r[l]=t(e[o],o,l,i);}}else r=[];return r}let lW=e=>e?iM(e)?iH(e):lW(e.parent):null,lK=S(Object.create(null),{$:e=>e,$el:e=>e.vnode.el,$data:e=>e.data,$props:e=>e.props,$attrs:e=>e.attrs,$slots:e=>e.slots,$refs:e=>e.refs,$parent:e=>lW(e.parent),$root:e=>lW(e.root),$host:e=>e.ce,$emit:e=>e.emit,$options:e=>rn(e),$forceUpdate:e=>e.f||(e.f=()=>{t5(e.update);}),$nextTick:e=>e.n||(e.n=t3.bind(e.proxy)),$watch:e=>nx.bind(e)}),lz=(e,t)=>e!==g&&!e.__isScriptSetup&&w(e,t),lq={get({_:e},t){let n,l;if("__v_skip"===t)return  true;let{ctx:r,setupState:i,data:o,props:s,accessCache:a,type:u,appContext:c}=e;if("$"!==t[0]){let e=a[t];if(void 0!==e)switch(e){case 1:return i[t];case 2:return o[t];case 4:return r[t];case 3:return s[t]}else {if(lz(i,t))return a[t]=1,i[t];if(o!==g&&w(o,t))return a[t]=2,o[t];if(w(s,t))return a[t]=3,s[t];if(r!==g&&w(r,t))return a[t]=4,r[t];re&&(a[t]=0);}}let f=lK[t];return f?("$attrs"===t&&eU(e.attrs,"get",""),f(e)):(n=u.__cssModules)&&(n=n[t])?n:r!==g&&w(r,t)?(a[t]=4,r[t]):w(l=c.config.globalProperties,t)?l[t]:void 0},set({_:e},t,n){let{data:l,setupState:r,ctx:i}=e;return lz(r,t)?(r[t]=n,true):l!==g&&w(l,t)?(l[t]=n,true):!w(e.props,t)&&!("$"===t[0]&&t.slice(1)in e)&&(i[t]=n,true)},has({_:{data:e,setupState:t,accessCache:n,ctx:l,appContext:r,props:i,type:o}},s){let a;return !!(n[s]||e!==g&&"$"!==s[0]&&w(e,s)||lz(t,s)||w(i,s)||w(l,s)||w(lK,s)||w(r.config.globalProperties,s)||(a=o.__cssModules)&&a[s])},defineProperty(e,t,n){return null!=n.get?e._.accessCache[t]=0:w(n,"value")&&this.set(e,t,n.value,null),Reflect.defineProperty(e,t,n)}};S({},lq,{get(e,t){if(t!==Symbol.unscopables)return lq.get(e,t,e)},has:(e,t)=>"_"!==t[0]&&!q(t)});function l4(e){return k(e)?e.reduce((e,t)=>(e[t]=null,e),{}):e}let re=true;function rt(e,t,n){tZ(k(e)?e.map(e=>e.bind(t.proxy)):e.bind(t.proxy),t,n);}function rn(e){let t,n=e.type,{mixins:l,extends:r}=n,{mixins:i,optionsCache:o,config:{optionMergeStrategies:s}}=e.appContext,a=o.get(n);return a?t=a:i.length||l||r?(t={},i.length&&i.forEach(e=>rl(t,e,s,true)),rl(t,n,s)):t=n,R(n)&&o.set(n,t),t}function rl(e,t,n,l=false){let{mixins:r,extends:i}=t;for(let o in i&&rl(e,i,n,true),r&&r.forEach(t=>rl(e,t,n,true)),t)if(l&&"expose"===o);else {let l=rr[o]||n&&n[o];e[o]=l?l(e[o],t[o]):t[o];}return e}let rr={data:ri,props:ru,emits:ru,methods:ra,computed:ra,beforeCreate:rs,created:rs,beforeMount:rs,mounted:rs,beforeUpdate:rs,updated:rs,beforeDestroy:rs,beforeUnmount:rs,destroyed:rs,unmounted:rs,activated:rs,deactivated:rs,errorCaptured:rs,serverPrefetch:rs,components:ra,directives:ra,watch:function(e,t){if(!e)return t;if(!t)return e;let n=S(Object.create(null),e);for(let l in t)n[l]=rs(e[l],t[l]);return n},provide:ri,inject:function(e,t){return ra(ro(e),ro(t))}};function ri(e,t){return t?e?function(){return S(T(e)?e.call(this,this):e,T(t)?t.call(this,this):t)}:t:e}function ro(e){if(k(e)){let t={};for(let n=0;n<e.length;n++)t[e[n]]=e[n];return t}return e}function rs(e,t){return e?[...new Set([].concat(e,t))]:t}function ra(e,t){return e?S(Object.create(null),e,t):t}function ru(e,t){return e?k(e)&&k(t)?[...new Set([...e,...t])]:S(Object.create(null),l4(e),l4(null!=t?t:{})):t}function rc(){return {app:null,config:{isNativeTag:_,performance:false,globalProperties:{},optionMergeStrategies:{},errorHandler:void 0,warnHandler:void 0,compilerOptions:{}},mixins:[],components:{},directives:{},provides:Object.create(null),optionsCache:new WeakMap,propsCache:new WeakMap,emitsCache:new WeakMap}}let rf=0,rd=null;let rh=(e,t)=>"modelValue"===t||"model-value"===t?e.modelModifiers:e[`${t}Modifiers`]||e[`${j(t)}Modifiers`]||e[`${V(t)}Modifiers`];function rg(e,t,...n){let l;if(e.isUnmounted)return;let r=e.vnode.props||g,i=n,o=t.startsWith("update:"),s=o&&rh(r,t.slice(7));s&&(s.trim&&(i=n.map(e=>E(e)?e.trim():e)),s.number&&(i=i.map(W)));let a=r[l=U(t)]||r[l=U(j(t))];!a&&o&&(a=r[l=U(V(t))]),a&&tZ(a,e,6,i);let u=r[l+"Once"];if(u){if(e.emitted){if(e.emitted[l])return}else e.emitted={};e.emitted[l]=true,tZ(u,e,6,i);}}let rv=new WeakMap;function rm(e,t){return !!e&&!!y(t)&&(w(e,(t="Once"===(t=t.slice(2))?t:t.replace(/Once$/,""))[0].toLowerCase()+t.slice(1))||w(e,V(t))||w(e,t))}function r_(e){let t,n,{type:l,vnode:r,proxy:i,withProxy:o,propsOptions:[s],slots:a,attrs:u,emit:c,render:f,renderCache:d,props:p,data:h,setupState:g,ctx:v,inheritAttrs:m}=e,_=no(e);try{if(4&r.shapeFlag){let e=o||i;t=iS(f.call(e,e,d,p,g,h,v)),n=u;}else t=iS(l.length>1?l(p,{attrs:u,slots:a,emit:c}):l(p,null)),n=l.props?u:rb(u);}catch(n){r9.length=0,tY(n,e,1),t=ig(r3);}let y=t;if(n&&false!==m){let e=Object.keys(n),{shapeFlag:t}=y;e.length&&7&t&&(s&&e.some(b)&&(n=rS(n,s)),y=im(y,n,false,true));}return r.dirs&&((y=im(y,null,false,true)).dirs=y.dirs?y.dirs.concat(r.dirs):r.dirs),r.transition&&nz(y.type.__isTeleport&&nK(y)||y,r.transition),t=y,no(_),t}function ry(e,t=true){let n;for(let t=0;t<e.length;t++){let l=e[t];if(!ia(l))return;if(l.type!==r3||"v-if"===l.children)if(n)return;else n=l;}return n}let rb=e=>{let t;for(let n in e)("class"===n||"style"===n||y(n))&&((t||(t={}))[n]=e[n]);return t},rS=(e,t)=>{let n={};for(let l in e)b(l)&&l.slice(9)in t||(n[l]=e[l]);return n};function rC(e,t,n){let l=Object.keys(t);if(l.length!==Object.keys(e).length)return  true;for(let r=0;r<l.length;r++){let i=l[r];if(!w(e,i)||rx(t,e,i)&&!rm(n,i))return  true}return  false}function rx(e,t,n){let l=e[n],r=t[n];return "style"===n&&R(l)&&R(r)?!ei(l,r):l!==r}function rw({vnode:e,parent:t,suspense:n},l){for(;t;){let n=t.subTree;if(n.suspense&&n.suspense.activeBranch===e&&(n.suspense.vnode.el=n.el=l,e=n),n===e)(e=t.vnode).el=l,t=t.parent;else break}n&&n.activeBranch===e&&(n.vnode.el=l);}let rk={},rT=e=>Object.getPrototypeOf(e)===rk;function rE(e,t,n,l){let r,[i,o]=e.propsOptions,s=false;if(t)for(let a in t){let u;if(M(a))continue;let c=t[a];i&&w(i,u=j(a))?o&&o.includes(u)?(r||(r={}))[u]=c:n[u]=c:rm(e.emitsOptions,a)||a in l&&c===l[a]||(l[a]=c,s=true);}if(o){let t=tb(n),l=r||g;for(let r=0;r<o.length;r++){let s=o[r];n[s]=rA(i,t,s,l[s],e,!w(l,s));}}return s}function rA(e,t,n,l,r,i){let o=e[n];if(null!=o){let e=w(o,"default");if(e&&void 0===l){let e=o.default;if(o.type!==Function&&!o.skipFactory&&T(e)){let{propsDefaults:i}=r;if(n in i)l=i[n];else {let o=iN(r);l=i[n]=e.call(null,t),o();}}else l=e;r.ce&&r.ce._setProp(n,l);}o[0]&&(i&&!e?l=false:o[1]&&(""===l||l===V(n))&&(l=true));}return l}let rR=new WeakMap;function rO(e){return !("$"===e[0]||M(e))}let rN=e=>"_"===e||"_ctx"===e||"$stable"===e,rP=e=>k(e)?e.map(iS):[iS(e)],rM=(e,t,n)=>{if(t._n)return t;let l=nc((...e)=>rP(t(...e)),n);return l._c=false,l},rL=(e,t,n)=>{let l=e._ctx;for(let n in e){if(rN(n))continue;let r=e[n];if(T(r))t[n]=rM(n,r,l);else if(null!=r){let e=rP(r);t[n]=()=>e;}}},rI=(e,t)=>{let n=rP(t);e.slots.default=()=>n;},rj=(e,t,n)=>{for(let l in t)(n||!rN(l))&&(e[l]=t[l]);},rF=r2;function rV(e){return rU(e)}function rU(e,t){var n;let l,r;z().__VUE__=true;let{insert:i,remove:o,patchProp:s,createElement:a,createText:u,createComment:c,setText:f,setElementText:d,parentNode:p,nextSibling:h,setScopeId:_=m,insertStaticContent:y}=e,b=(e,t,n,l=null,r=null,i=null,o,s=null,a=!!t.dynamicChildren)=>{if(e===t)return;e&&!iu(e,t)&&(l=et(e),J(e,r,i,true),e=null),-2===t.patchFlag&&(a=false,t.dynamicChildren=null),t.dynamicChildren&&e&&e.dynamicChildren&&e.dynamicChildren.hasOnce&&(t.dynamicChildren===v&&(t.dynamicChildren=[]),t.dynamicChildren.hasOnce=true);let{type:u,ref:c,shapeFlag:f}=t;switch(u){case r4:C(e,t,n,l);break;case r3:x(e,t,n,l);break;case r5:null==e&&k(t,n,l,o);break;case r8:F(e,t,n,l,r,i,o,s,a);break;default:1&f?E(e,t,n,l,r,i,o,s,a):6&f?D(e,t,n,l,r,i,o,s,a):64&f?u.process(e,t,n,l,r,i,o,s,a,el):128&f&&u.process(e,t,n,l,r,i,o,s,a,el);}null!=c&&r?n1(c,e&&e.ref,i,t||e,!t):null==c&&e&&null!=e.ref&&n1(e.ref,null,i,e,true);},C=(e,t,n,l)=>{if(null==e)i(t.el=u(t.children),n,l);else {let n=t.el=e.el;t.children!==e.children&&f(n,t.children);}},x=(e,t,n,l)=>{null==e?i(t.el=c(t.children||""),n,l):t.el=e.el;},k=(e,t,n,l)=>{[e.el,e.anchor]=y(e.children,t,n,l,e.el,e.anchor);},E=(e,t,n,l,r,i,o,s,a)=>{if("svg"===t.type?o="svg":"math"===t.type&&(o="mathml"),null==e)A(t,n,l,r,i,o,s,a);else {let n=e.el&&e.el._isVueCE?e.el:null;try{n&&n._beginPatch(),P(e,t,r,i,o,s,a);}finally{n&&n._endPatch();}}},A=(e,t,n,l,r,o,u,c)=>{let f,p,{props:h,shapeFlag:g,transition:v,dirs:m}=e;if(f=e.el=a(e.type,o,h&&h.is,h),8&g?d(f,e.children):16&g&&N(e.children,f,null,l,r,rB(e,o),u,c),m&&nd(e,null,l,"created"),O(f,e,e.scopeId,u,l),h){for(let e in h)"value"===e||M(e)||s(f,e,null,h[e],o,l);"value"in h&&s(f,"value",null,h.value,o),(p=h.onVnodeBeforeMount)&&ik(p,l,e);}m&&nd(e,null,l,"beforeMount");let _=rH(r,v);_?v.beforeEnter(f):v&&!v.persisted&&(f[rX]=true),i(f,t,n),((p=h&&h.onVnodeMounted)||_||m)&&rF(()=>{p&&ik(p,l,e),_&&v.enter(f),m&&nd(e,null,l,"mounted");},r);},O=(e,t,n,l,r)=>{if(n&&_(e,n),l)for(let t=0;t<l.length;t++)_(e,l[t]);if(r){let n=r.subTree;if(t===n||rq(n.type)&&(n.ssContent===t||n.ssFallback===t)){let t=r.vnode;O(e,t,t.scopeId,t.slotScopeIds,r.parent);}}},N=(e,t,n,l,r,i,o,s,a=0)=>{for(let u=a;u<e.length;u++)b(null,e[u]=s?iC(e[u]):iS(e[u]),t,n,l,r,i,o,s);},P=(e,t,n,l,r,i,o)=>{let a,u=t.el=e.el,{patchFlag:c,dynamicChildren:f,dirs:p}=t;c|=16&e.patchFlag;let h=e.props||g,v=t.props||g;if(n&&r$(n,false),(a=v.onVnodeBeforeUpdate)&&ik(a,n,t,e),p&&nd(t,e,n,"beforeUpdate"),n&&r$(n,true),f&&(!e.dynamicChildren||e.dynamicChildren.length!==f.length)&&(c=0,o=false,f=null),(h.innerHTML&&null==v.innerHTML||h.textContent&&null==v.textContent)&&d(u,""),f?L(e.dynamicChildren,f,u,n,l,rB(t,r),i):o||K(e,t,u,null,n,l,rB(t,r),i,false),c>0){if(16&c)I(u,h,v,n,r);else if(2&c&&h.class!==v.class&&s(u,"class",null,v.class,r),4&c&&s(u,"style",h.style,v.style,r),8&c){let e=t.dynamicProps;for(let t=0;t<e.length;t++){let l=e[t],i=h[l],o=v[l];(o!==i||"value"===l)&&s(u,l,i,o,r,n);}}1&c&&e.children!==t.children&&d(u,t.children);}else o||null!=f||I(u,h,v,n,r);((a=v.onVnodeUpdated)||p)&&rF(()=>{a&&ik(a,n,t,e),p&&nd(t,e,n,"updated");},l);},L=(e,t,n,l,r,i,o)=>{for(let s=0;s<t.length;s++){let a=e[s],u=t[s],c=a.el||rz(a),f=c&&(a.type===r8||!iu(a,u)||198&a.shapeFlag)?p(c):n;b(a,u,f,null,l,r,i,o,true);}},I=(e,t,n,l,r)=>{if(t!==n){if(t!==g)for(let i in t)M(i)||i in n||s(e,i,t[i],null,r,l);for(let i in n){if(M(i))continue;let o=n[i],a=t[i];o!==a&&"value"!==i&&s(e,i,a,o,r,l);}"value"in n&&s(e,"value",t.value,n.value,r);}},F=(e,t,n,l,r,o,s,a,c)=>{let f=t.el=e?e.el:u(""),d=t.anchor=e?e.anchor:u(""),{patchFlag:p,dynamicChildren:h,slotScopeIds:g}=t;g&&(a=a?a.concat(g):g),null==e?(i(f,n,l),i(d,n,l),N(t.children||[],n,d,r,o,s,a,c)):p>0&&64&p&&h&&e.dynamicChildren&&e.dynamicChildren.length===h.length?(L(e.dynamicChildren,h,n,r,o,s,a),(null!=t.key||r&&t===r.subTree)&&rW(e,t,true)):K(e,t,n,d,r,o,s,a,c);},D=(e,t,n,l,r,i,o,s,a)=>{t.slotScopeIds=s,null==e?512&t.shapeFlag?r.ctx.activate(t,n,l,o,a):U(t,n,l,r,i,o,a):B(e,t,a);},U=(e,t,n,l,r,i,o)=>{let s=e.component=iA(e,l,r);if(ld(e)&&(s.ctx.renderer=el),iI(s,false,o),s.asyncDep){if(r&&r.registerDep(s,H,o,i),!e.el){let l=s.subTree=ig(r3);x(null,l,t,n),e.placeholder=l.el;}}else H(s,e,t,n,r,i,o);},B=(e,t,n)=>{let l=t.component=e.component;if(function(e,t,n){let{props:l,children:r,component:i}=e,{props:o,children:s,patchFlag:a}=t,u=i.emitsOptions;if(t.dirs||t.transition)return  true;if(!n||!(a>=0))return (!!r||!!s)&&(!s||!s.$stable)||l!==o&&(l?!o||rC(l,o,u):!!o);if(1024&a)return  true;if(16&a)return l?rC(l,o,u):!!o;if(8&a){let e=t.dynamicProps;for(let t=0;t<e.length;t++){let n=e[t];if(rx(o,l,n)&&!rm(u,n))return  true}}return  false}(e,t,n))if(l.asyncDep&&!l.asyncResolved){t.el=e.el,t.placeholder=e.placeholder,W(l,t,n);return}else l.next=t,l.update();else t.el=e.el,t.placeholder=e.placeholder,l.vnode=t;},H=(e,t,n,l,i,o,s)=>{e.scope.on();let a=e.effect=new em(()=>{if(e.isMounted){let t,{next:n,bu:l,u:r,parent:a,vnode:c}=e;{let t=function e(t){let n=t.subTree.component;if(n)if(n.asyncDep&&!n.asyncResolved)return n;else return e(n)}(e);if(t){n&&(n.el=c.el,W(e,n,s)),t.asyncDep.then(()=>{let t=()=>{8&e.job.flags||(i&&i.pendingBranch?rF(t,i):u());};t.flags=48,rF(t,i);});return}}let f=n;r$(e,false),n?(n.el=c.el,W(e,n,s)):n=c,l&&$(l),(t=n.props&&n.props.onVnodeBeforeUpdate)&&ik(t,a,n,c),r$(e,true);let d=r_(e),h=e.subTree;e.subTree=d,b(h,d,p(h.el||rz(h)),et(h),e,i,o),n.el=d.el,null===f&&rw(e,d.el),r&&rF(r,i),(t=n.props&&n.props.onVnodeUpdated)&&rF(()=>ik(t,a,n,c),i);}else {let s,{el:a,props:u}=t,{bm:c,m:f,parent:d,root:p,type:h}=e,g=lu(t);if(r$(e,false),c&&$(c),!g&&(s=u&&u.onVnodeBeforeMount)&&ik(s,d,t),r$(e,true),a&&r);else {p.ce&&p.ce._hasShadowRoot()&&p.ce._injectChildStyle(h,e.parent?e.parent.type:void 0);let r=e.subTree=r_(e);b(null,r,n,l,e,i,o),t.el=r.el;}if(f&&rF(f,i),!g&&(s=u&&u.onVnodeMounted)){let e=t;rF(()=>ik(s,d,e),i);}(256&t.shapeFlag||d&&lu(d.vnode)&&256&d.vnode.shapeFlag)&&e.a&&rF(e.a,i),e.isMounted=true,t=n=l=null;}});e.scope.off();let u=e.update=a.run.bind(a),c=e.job=a.runIfDirty.bind(a);c.i=e,c.id=e.uid,a.scheduler=()=>t5(c),r$(e,true),u();},W=(e,t,n)=>{t.component=e;let l=e.vnode.props;e.vnode=t,e.next=null,function(e,t,n,l){let{props:r,attrs:i,vnode:{patchFlag:o}}=e,s=tb(r),[a]=e.propsOptions,u=false;if((l||o>0)&&!(16&o)){if(8&o){let n=e.vnode.dynamicProps;for(let l=0;l<n.length;l++){let o=n[l];if(rm(e.emitsOptions,o))continue;let c=t[o];if(a)if(w(i,o))c!==i[o]&&(i[o]=c,u=true);else {let t=j(o);r[t]=rA(a,s,t,c,e,false);}else c!==i[o]&&(i[o]=c,u=true);}}}else {let l;for(let o in rE(e,t,r,i)&&(u=true),s)t&&(w(t,o)||(l=V(o))!==o&&w(t,l))||(a?n&&(void 0!==n[o]||void 0!==n[l])&&(r[o]=rA(a,s,o,void 0,e,true)):delete r[o]);if(i!==s)for(let e in i)t&&w(t,e)||(delete i[e],u=true);}u&&eB(e.attrs,"set","");}(e,t.props,l,n),((e,t,n)=>{let{vnode:l,slots:r}=e,i=true,o=g;if(32&l.shapeFlag){let e=t._;e?n&&1===e?i=false:rj(r,t,n):(i=!t.$stable,rL(t,r)),o=t;}else t&&(rI(e,t),o={default:1});if(i)for(let e in r)rN(e)||null!=o[e]||delete r[e];})(e,t.children,n),eO(),ne(e),eN();},K=(e,t,n,l,r,i,o,s,a=false)=>{let u=e&&e.children,c=e?e.shapeFlag:0,f=t.children,{patchFlag:p,shapeFlag:h}=t;if(p>0){if(128&p)return void G(u,f,n,l,r,i,o,s,a);else if(256&p)return void q(u,f,n,l,r,i,o,s,a)}8&h?(16&c&&ee(u,r,i),f!==u&&d(n,f)):16&c?16&h?G(u,f,n,l,r,i,o,s,a):ee(u,r,i,true):(8&c&&d(n,""),16&h&&N(f,n,l,r,i,o,s,a));},q=(e,t,n,l,r,i,o,s,a)=>{let u;e=e||v,t=t||v;let c=e.length,f=t.length,d=Math.min(c,f);for(u=0;u<d;u++){let l=t[u]=a?iC(t[u]):iS(t[u]);b(e[u],l,n,null,r,i,o,s,a);}c>f?ee(e,r,i,true,false,d):N(t,n,l,r,i,o,s,a,d);},G=(e,t,n,l,r,i,o,s,a)=>{let u=0,c=t.length,f=e.length-1,d=c-1;for(;u<=f&&u<=d;){let l=e[u],c=t[u]=a?iC(t[u]):iS(t[u]);if(iu(l,c))b(l,c,n,null,r,i,o,s,a);else break;u++;}for(;u<=f&&u<=d;){let l=e[f],u=t[d]=a?iC(t[d]):iS(t[d]);if(iu(l,u))b(l,u,n,null,r,i,o,s,a);else break;f--,d--;}if(u>f){if(u<=d){let e=d+1,f=e<c?t[e].el:l;for(;u<=d;)b(null,t[u]=a?iC(t[u]):iS(t[u]),n,f,r,i,o,s,a),u++;}}else if(u>d)for(;u<=f;)J(e[u],r,i,true),u++;else {let p,h=u,g=u,m=new Map;for(u=g;u<=d;u++){let e=t[u]=a?iC(t[u]):iS(t[u]);null!=e.key&&m.set(e.key,u);}let _=0,y=d-g+1,S=false,C=0,x=Array(y);for(u=0;u<y;u++)x[u]=0;for(u=h;u<=f;u++){let l,c=e[u];if(_>=y){J(c,r,i,true);continue}if(null!=c.key)l=m.get(c.key);else for(p=g;p<=d;p++)if(0===x[p-g]&&iu(c,t[p])){l=p;break} void 0===l?J(c,r,i,true):(x[l-g]=u+1,l>=C?C=l:S=true,b(c,t[l],n,null,r,i,o,s,a),_++);}let w=S?function(e){let t,n,l,r,i,o=e.slice(),s=[0],a=e.length;for(t=0;t<a;t++){let a=e[t];if(0!==a){if(e[n=s[s.length-1]]<a){o[t]=n,s.push(t);continue}for(l=0,r=s.length-1;l<r;)e[s[i=l+r>>1]]<a?l=i+1:r=i;a<e[s[l]]&&(l>0&&(o[t]=s[l-1]),s[l]=t);}}for(l=s.length,r=s[l-1];l-- >0;)s[l]=r,r=o[r];return s}(x):v;for(p=w.length-1,u=y-1;u>=0;u--){let e=g+u,f=t[e],d=t[e+1],h=e+1<c?d.el||rz(d):l;0===x[u]?b(null,f,n,h,r,i,o,s,a):S&&(p<0||u!==w[p]?X(f,n,h,2):p--);}}},X=(e,t,n,l,r=null)=>{let{el:s,type:a,transition:u,children:c,shapeFlag:f}=e;if(6&f)return void X(e.component.subTree,t,n,l);if(128&f)return void e.suspense.move(t,n,l);if(64&f)return void a.move(e,t,n,el);if(a===r8){i(s,t,n);for(let e=0;e<c.length;e++)X(c[e],t,n,l);i(e.anchor,t,n);return}if(a===r5)return void(({el:e,anchor:t},n,l)=>{let r;for(;e&&e!==t;)r=h(e),i(e,n,l),e=r;i(t,n,l);})(e,t,n);if(2!==l&&1&f&&u)if(0===l)u.persisted&&!s[nI]?i(s,t,n):(u.beforeEnter(s),i(s,t,n),rF(()=>u.enter(s),r));else {let{leave:l,delayLeave:r,afterLeave:a}=u,c=()=>{e.ctx.isUnmounted?o(s):i(s,t,n);},f=()=>{let e=s._isLeaving||!!s[nI];s._isLeaving&&s[nI](true),u.persisted&&!e?c():l(s,()=>{c(),a&&a();});};r?r(s,c,f):f();}else i(s,t,n);},J=(e,t,n,l=false,r=false)=>{let i,{type:o,props:s,ref:a,children:u,dynamicChildren:c,shapeFlag:f,patchFlag:d,dirs:p,cacheIndex:h,memo:g}=e;if((-2===d||c&&c.hasOnce)&&(r=false),null!=a&&(eO(),n1(a,null,n,e,true),eN()),null==h||e.ctx&&e.ctx!==t||(t.renderCache[h]=void 0),256&f&&t.ctx.deactivate(e))return;let v=1&f&&p,m=!lu(e);if(m&&(i=s&&s.onVnodeBeforeUnmount)&&ik(i,t,e),6&f)Q(e.component,n,l);else {if(128&f)return void e.suspense.unmount(n,l);v&&nd(e,null,t,"beforeUnmount"),64&f?e.type.remove(e,t,n,el,l):c&&!c.hasOnce&&(o!==r8||d>0&&64&d)?ee(c,t,n,false,true):(o===r8&&384&d||!r&&16&f)&&ee(u,t,n),l&&Z(e);}let _=null!=g&&null==h;(m&&(i=s&&s.onVnodeUnmounted)||v||_)&&rF(()=>{i&&ik(i,t,e),v&&nd(e,null,t,"unmounted"),_&&(e.el=null);},n);},Z=e=>{let{type:t,el:n,anchor:l,transition:r}=e,i=t===r8;if(i&&!r)return void Y(n,l);if(t===r5){(({el:e,anchor:t})=>{let n;for(;e&&e!==t;)n=h(e),o(e),e=n;o(t);})(e),r&&!r.persisted&&r.afterLeave&&r.afterLeave();return}let s=i?nG(e):e,a=()=>{i?p(n)&&Y(n,l):o(n),r&&!r.persisted&&r.afterLeave&&r.afterLeave();};if(s&&1&s.shapeFlag&&r&&!r.persisted){let{leave:e,delayLeave:t}=r,n=s.el,l=()=>e(n,a);t?t(n,a,l):l();}else a();},Y=(e,t)=>{let n;for(;e!==t;)n=h(e),o(e),e=n;o(t);},Q=(e,t,n)=>{let{bum:l,scope:r,job:i,subTree:o,um:s,m:a,a:u}=e;rK(a),rK(u),l&&$(l),r.stop(),i?(i.flags|=8,J(o,e,t,n)):o&&(o.transition=e.vnode.transition,J(o,e,t,n)),s&&rF(s,t);let c=()=>{e.isUnmounted=true;};c.flags=16,rF(c,t);},ee=(e,t,n,l=false,r=false,i=0)=>{for(let o=i;o<e.length;o++)J(e[o],t,n,l,r);},et=e=>{if(6&e.shapeFlag)return et(e.component.subTree);if(128&e.shapeFlag)return e.suspense.next();let t=h(e.anchor||e.el),n=t&&t[nT];return n?h(n):t},en=(e,t,n)=>{!function(e,t){if(nn)return e();let n=void 0===t?void 0:new Set(t1);e(),nn=true;try{ne(void 0,t),nt(void 0,n,t);}finally{nn=false;}}(()=>{null==e?t._vnode&&J(t._vnode,null,null,true):b(t._vnode||null,e,t,null,null,null,n),t._vnode=e;},e&&t._vnode?void 0:e&&e.component?e.component.uid:iE);},el={p:b,um:J,m:X,r:Z,mt:U,mc:N,pc:K,pbc:L,n:et,o:e};return {render:en,hydrate:l,createApp:(n=l,function(e,t=null){T(e)||(e=S({},e)),null==t||R(t)||(t=null);let l=rc(),r=new WeakSet,i=[],o=false,s=l.app={_uid:rf++,_component:e,_props:t,_container:null,_context:l,_instance:null,version:iJ,get config(){return l.config},set config(e){},use:(e,...t)=>(r.has(e)||(e&&T(e.install)?(r.add(e),e.install(s,...t)):T(e)&&(r.add(e),e(s,...t))),s),mixin:e=>(l.mixins.includes(e)||l.mixins.push(e),s),component:(e,t)=>t?(l.components[e]=t,s):l.components[e],directive:(e,t)=>t?(l.directives[e]=t,s):l.directives[e],mount(r,i,a){if(!o){let u=s._ceVNode||ig(e,t);return u.appContext=l,true===a?a="svg":false===a&&(a=void 0),i&&n?n(u,r):en(u,r,a),o=true,s._container=r,r.__vue_app__=s,iH(u.component)}},onUnmount(e){i.push(e);},unmount(){o&&(tZ(i,s._instance,16),en(null,s._container),delete s._container.__vue_app__);},provide:(e,t)=>(l.provides[e]=t,s),runWithContext(e){let t=rd;rd=s;try{return e()}finally{rd=t;}}};return s})}}function rB({type:e,props:t},n){return "svg"===n&&"foreignObject"===e||"mathml"===n&&"annotation-xml"===e&&t&&t.encoding&&t.encoding.includes("html")?void 0:n}function r$({effect:e,job:t},n){n?(e.flags|=32,t.flags|=4):(e.flags&=-33,t.flags&=-5);}function rH(e,t){return (!e||e&&!e.pendingBranch)&&t&&!t.persisted}function rW(e,t,n=false){let l=e.children,r=t.children;if(k(l)&&k(r))for(let e=0;e<l.length;e++){let t=l[e],i=r[e];1&i.shapeFlag&&!i.dynamicChildren&&((i.patchFlag<=0||32===i.patchFlag)&&((i=r[e]=iC(r[e])).el=t.el),n||-2===i.patchFlag||rW(t,i)),i.type===r4&&(-1===i.patchFlag&&(i=r[e]=iC(i)),i.el=t.el),i.type!==r3||i.el||(i.el=t.el);}}function rK(e){if(e)for(let t=0;t<e.length;t++)e[t].flags|=8;}function rz(e){if(e.placeholder)return e.placeholder;let t=e.component;if(t)return rz(t.subTree);let n=e.suspense;return n&&n.activeBranch?rz(n.activeBranch):null}let rq=e=>e.__isSuspense,rX=Symbol("_deferredEnter");function r2(e,t){t&&t.pendingBranch?k(e)?t.effects.push(...e):t.effects.push(e):t7(e);}let r8=Symbol.for("v-fgt"),r4=Symbol.for("v-txt"),r3=Symbol.for("v-cmt"),r5=Symbol.for("v-stc"),r9=[],r7=null;function ie(e=false){r9.push(r7=e?null:[]);}function it(){r9.pop(),r7=r9[r9.length-1]||null;}let il=1;function ir(e,t=false){il+=e,e<0&&r7&&t&&(r7.hasOnce=true);}function ii(e){return e.dynamicChildren=il>0?r7||v:null,it(),il>0&&r7&&r7.push(e),e}function io(e,t,n,l,r,i){return ii(ih(e,t,n,l,r,i,true))}function is(e,t,n,l,r){return ii(ig(e,t,n,l,r,true))}function ia(e){return !!e&&true===e.__v_isVNode}function iu(e,t){return e.type===t.type&&e.key===t.key}let id=({key:e})=>null!=e?e:null,ip=({ref:e,ref_key:t,ref_for:n})=>("number"==typeof e&&(e=""+e),null!=e?E(e)||tw(e)||T(e)?{i:nr,r:e,k:t,f:!!n}:e:null);function ih(e,t=null,n=null,l=0,r=null,i=+(e!==r8),o=false,s=false){let a={__v_isVNode:true,__v_skip:true,type:e,props:t,key:t&&id(t),ref:t&&ip(t),scopeId:ni,slotScopeIds:null,children:n,component:null,suspense:null,ssContent:null,ssFallback:null,dirs:null,transition:null,el:null,anchor:null,target:null,targetStart:null,targetAnchor:null,staticCount:0,shapeFlag:i,patchFlag:l,dynamicProps:r,dynamicChildren:null,appContext:null,ctx:nr};return s?(ix(a,n),128&i&&e.normalize(a)):n&&(a.shapeFlag|=E(n)?8:16),il>0&&!o&&r7&&(a.patchFlag>0||6&i)&&32!==a.patchFlag&&r7.push(a),a}let ig=function(e,t=null,n=null,l=0,r=null,i=false){var o;if(e&&e!==lL||(e=r3),ia(e)){let l=im(e,t,true);return n&&ix(l,n),il>0&&!i&&r7&&(6&l.shapeFlag?r7[r7.indexOf(e)]=l:r7.push(l)),l.patchFlag=-2,l}if(T(o=e)&&"__vccOpts"in o&&(e=e.__vccOpts),t){let{class:e,style:n}=t=iv(t);e&&!E(e)&&(t.class=Y(e)),R(n)&&(ty(n)&&!k(n)&&(n=S({},n)),t.style=G(n));}let s=E(e)?1:rq(e)?128:e.__isTeleport?64:R(e)?4:2*!!T(e);return ih(e,t,n,l,r,s,i,true)};function iv(e){return e?ty(e)?S({},e):rT(e)?S({},e[iU]||e):e:null}function im(e,t,n=false,l=false){let{props:r,ref:i,patchFlag:o,children:s,transition:a}=e,u=t?iw(r||{},t):r,c={__v_isVNode:true,__v_skip:true,type:e.type,props:u,key:u&&id(u),ref:t&&t.ref?n&&i?k(i)?i.concat(ip(t)):[i,ip(t)]:ip(t):i,scopeId:e.scopeId,slotScopeIds:e.slotScopeIds,children:s,target:e.target,targetStart:e.targetStart,targetAnchor:e.targetAnchor,staticCount:e.staticCount,shapeFlag:e.shapeFlag,patchFlag:t&&e.type!==r8?-1===o?16:16|o:o,dynamicProps:e.dynamicProps,dynamicChildren:e.dynamicChildren,appContext:e.appContext,dirs:e.dirs,transition:a,component:e.component,suspense:e.suspense,ssContent:e.ssContent&&im(e.ssContent),ssFallback:e.ssFallback&&im(e.ssFallback),placeholder:e.placeholder,el:e.el,anchor:e.anchor,ctx:e.ctx,ce:e.ce,cacheIndex:e.cacheIndex};return a&&l&&nz(c,a.clone(c)),c}function i_(e=" ",t=0){return ig(r4,null,e,t)}function ib(e="",t=false){return t?(ie(),is(r3,null,e)):ig(r3,null,e)}function iS(e){return null==e||"boolean"==typeof e?ig(r3):k(e)?ig(r8,null,e.slice()):ia(e)?iC(e):ig(r4,null,String(e))}function iC(e){return null===e.el&&-1!==e.patchFlag||e.memo?e:im(e)}function ix(e,t){let n=0,{shapeFlag:l}=e;if(null==t)t=null;else if(k(t))n=16;else if("object"==typeof t)if(65&l){let n=t.default;n&&(n._c&&(n._d=false),ix(e,n()),n._c&&(n._d=true));return}else {n=32;let l=t._;l||rT(t)?3===l&&nr&&(1===nr.slots._?t._=1:(t._=2,e.patchFlag|=1024)):t._ctx=nr;}else if(T(t)){if(65&l)return void ix(e,{default:t});t={default:t,_ctx:nr},n=32;}else t=String(t),64&l?(n=16,t=[i_(t)]):n=8;e.children=t,e.shapeFlag|=n;}function iw(...e){let t={};for(let n=0;n<e.length;n++){let l=e[n];for(let e in l)if("class"===e)t.class!==l.class&&(t.class=Y([t.class,l.class]));else if("style"===e)t.style=G([t.style,l.style]);else if(y(e)){let n=t[e],r=l[e];r&&n!==r&&!(k(n)&&n.includes(r))?t[e]=n?[].concat(n,r):r:null!=r||null!=n||b(e)||(t[e]=r);}else ""!==e&&(t[e]=l[e]);}return t}function ik(e,t,n,l=null){tZ(e,t,7,[n,l]);}let iT=rc(),iE=0;function iA(e,t,n){let l=e.type,r=(t?t.appContext:e.appContext)||iT,i={uid:iE++,vnode:e,type:l,parent:t,appContext:r,root:null,next:null,subTree:null,effect:null,update:null,job:null,scope:new ed(true),render:null,proxy:null,exposed:null,exposeProxy:null,withProxy:null,provides:t?t.provides:Object.create(r.provides),ids:t?t.ids:["",0,0],accessCache:null,renderCache:[],components:null,directives:null,propsOptions:function e(t,n,l=false){let r=l?rR:n.propsCache,i=r.get(t);if(i)return i;let o=t.props,s={},a=[],u=false;if(!T(t)){let r=t=>{u=true;let[l,r]=e(t,n,true);S(s,l),r&&a.push(...r);};!l&&n.mixins.length&&n.mixins.forEach(r),t.extends&&r(t.extends),t.mixins&&t.mixins.forEach(r);}if(!o&&!u)return R(t)&&r.set(t,v),v;if(k(o))for(let e=0;e<o.length;e++){let t=j(o[e]);rO(t)&&(s[t]=g);}else if(o)for(let e in o){let t=j(e);if(rO(t)){let n=o[e],l=s[t]=k(n)||T(n)?{type:n}:S({},n),r=l.type,i=false,u=true;if(k(r))for(let e=0;e<r.length;++e){let t=r[e],n=T(t)&&t.name;if("Boolean"===n){i=true;break}"String"===n&&(u=false);}else i=T(r)&&"Boolean"===r.name;l[0]=i,l[1]=u,(i||w(l,"default"))&&a.push(t);}}let c=[s,a];return R(t)&&r.set(t,c),c}(l,r),emitsOptions:function e(t,n,l=false){let r=l?rv:n.emitsCache,i=r.get(t);if(void 0!==i)return i;let o=t.emits,s={},a=false;if(!T(t)){let r=t=>{let l=e(t,n,true);l&&(a=true,S(s,l));};!l&&n.mixins.length&&n.mixins.forEach(r),t.extends&&r(t.extends),t.mixins&&t.mixins.forEach(r);}return o||a?(k(o)?o.forEach(e=>s[e]=null):S(s,o),R(t)&&r.set(t,s),s):(R(t)&&r.set(t,null),null)}(l,r),emit:null,emitted:null,propsDefaults:g,inheritAttrs:l.inheritAttrs,ctx:g,data:g,props:g,attrs:g,slots:g,refs:g,setupState:g,setupContext:null,suspense:n,suspenseId:n?n.pendingId:0,asyncDep:null,asyncResolved:false,isMounted:false,isUnmounted:false,isDeactivated:false,bc:null,c:null,bm:null,m:null,bu:null,u:null,um:null,bum:null,da:null,a:null,rtg:null,rtc:null,ec:null,sp:null};return i.ctx={_:i},i.root=t?t.root:i,i.emit=rg.bind(null,i),e.ce&&e.ce(i),i}let iR=null,iO=()=>iR||nr;{let e=z(),t=(t,n)=>{let l;return (l=e[t])||(l=e[t]=[]),l.push(n),e=>{l.length>1?l.forEach(t=>t(e)):l[0](e);}};s=t("__VUE_INSTANCE_SETTERS__",e=>iR=e),a=t("__VUE_SSR_SETTERS__",e=>iL=e);}let iN=e=>{let t=iR;return s(e),e.scope.on(),()=>{e.scope.off(),s(t);}},iP=()=>{iR&&iR.scope.off(),s(null);};function iM(e){return 4&e.vnode.shapeFlag}let iL=false;function iI(e,t=false,n=false){t&&a(t);let{props:l,children:r}=e.vnode,i=iM(e);!function(e,t,n,l=false){let r={},i=Object.create(rk);for(let n in e.propsDefaults=Object.create(null),rE(e,t,r,i),e.propsOptions[0])n in r||(r[n]=void 0);n?e.props=l?r:td(r):e.type.props?e.props=r:e.props=i,e.attrs=i;}(e,l,i,t);var o=n||t;let s=e.slots=Object.create(rk);if(32&e.vnode.shapeFlag){let e=r._;e?(rj(s,r,o),o&&H(s,"_",e,true)):rL(r,s);}else r&&rI(e,r);let u=i?function(e,t){let n=e.type;e.accessCache=Object.create(null),e.proxy=new Proxy(e.ctx,lq);let{setup:l}=n;if(l){eO();let n=e.setupContext=l.length>1?i$(e):null,r=iN(e),i=tJ(l,e,0,[e.props,n]),o=O(i);if(eN(),r(),(o||e.sp)&&!lu(e)&&nZ(e),o){if(i.then(iP,iP),t)return i.then(n=>{a(true);try{ij(e,n,t);}finally{a(false);}}).catch(t=>{tY(t,e,0,void 0,true),e.ssrRender=(e,t)=>t("\x3c!----\x3e");});e.asyncDep=i;}else ij(e,i);}else iD(e);}(e,t):void 0;return t&&a(false),u}function ij(e,t,n){T(t)?e.type.__ssrInlineRender?e.ssrRender=t:e.render=t:R(t)&&(e.setupState=tM(t)),iD(e);}function iD(e,t,n){let l=e.type;if(!e.render){e.render=l.render||m;}{let t=iN(e);eO();try{!function(e){let t=rn(e),n=e.proxy,l=e.ctx;re=!1,t.beforeCreate&&rt(t.beforeCreate,e,"bc");let{data:r,computed:i,methods:o,watch:s,provide:a,inject:u,created:c,beforeMount:f,mounted:d,beforeUpdate:p,updated:h,activated:g,deactivated:v,beforeUnmount:_,unmounted:y,render:b,renderTracked:S,renderTriggered:C,errorCaptured:x,serverPrefetch:w,expose:A,inheritAttrs:O,components:N,directives:P}=t;if(u&&function(e,t){for(let n in k(e)&&(e=ro(e)),e){let l,r=e[n];tw(l=R(r)?"default"in r?nh(r.from||n,r.default,!0):nh(r.from||n):nh(r))?Object.defineProperty(t,n,{enumerable:!0,configurable:!0,get:()=>l.value,set:e=>l.value=e}):t[n]=l;}}(u,l),o)for(let e in o){let t=o[e];T(t)&&(l[e]=t.bind(n));}if(r){let t=r.call(n,n);R(t)&&(e.data=tf(t));}if(re=!0,i)for(let e in i){let t=i[e],r=T(t)?t.bind(n,n):T(t.get)?t.get.bind(n,n):m,o=iK({get:r,set:!T(t)&&T(t.set)?t.set.bind(n):m});Object.defineProperty(l,e,{enumerable:!0,configurable:!0,get:()=>o.value,set:e=>o.value=e});}if(s)for(let e in s)!function e(t,n,l,r){let i=r.includes(".")?nw(l,r):()=>l[r];if(E(t)){let e=n[t];T(e)&&nS(i,e);}else if(T(t))nS(i,t.bind(l));else if(R(t))if(k(t))t.forEach(t=>e(t,n,l,r));else {let e=T(t.handler)?t.handler.bind(l):n[t.handler];T(e)&&nS(i,e,t);}}(s[e],l,n,e);if(a){let e=T(a)?a.call(n):a;Reflect.ownKeys(e).forEach(t=>{np(t,e[t]);});}function M(e,t){k(t)?t.forEach(t=>e(t.bind(n))):t&&e(t.bind(n));}if(c&&rt(c,e,"c"),M(lC,f),M(lx,d),M(lw,p),M(lk,h),M(lg,g),M(lv,v),M(lN,x),M(lO,S),M(lR,C),M(lT,_),M(lE,y),M(lA,w),k(A))if(A.length){let t=e.exposed||(e.exposed={});A.forEach(e=>{Object.defineProperty(t,e,{get:()=>n[e],set:t=>n[e]=t,enumerable:!0});});}else e.exposed||(e.exposed={});b&&e.render===m&&(e.render=b),null!=O&&(e.inheritAttrs=O),N&&(e.components=N),P&&(e.directives=P),w&&nZ(e);}(e);}finally{eN(),t();}}}let iU=Symbol(),iB={get:(e,t)=>(eU(e,"get",""),t===iU?e:e[t])};function i$(e){return {attrs:new Proxy(e.attrs,iB),slots:e.slots,emit:e.emit,expose:t=>{e.exposed=t||{};}}}function iH(e){return e.exposed?e.exposeProxy||(e.exposeProxy=new Proxy(tM(tS(e.exposed)),{get:(t,n)=>n in t?t[n]:n in lK?lK[n](e):void 0,has:(e,t)=>t in e||t in lK})):e.proxy}function iW(e,t=true){return T(e)?e.displayName||e.name:e.name||t&&e.__name}let iK=(e,t)=>(function(e,t=false){let n,l;return T(e)?n=e:(n=e.get,l=e.set),new tU(n,l,t)})(e,iL);function iz(e,t,n){try{ir(-1);let l=arguments.length;if(2!==l)return l>3?n=Array.prototype.slice.call(arguments,2):3===l&&ia(n)&&(n=[n]),ig(e,t,n);if(!R(t)||k(t))return ig(e,null,t);if(ia(t))return ig(e,null,[t]);return ig(e,t)}finally{ir(1);}}let iJ="3.5.47",i4="u">typeof window&&window.trustedTypes;if(i4)try{p=i4.createPolicy("vue",{createHTML:e=>e});}catch(e){}let i3=p?e=>p.createHTML(e):e=>e,i5="u">typeof document?document:null,i9=i5&&i5.createElement("template"),i7={insert:(e,t,n)=>{t.insertBefore(e,n||null);},remove:e=>{let t=e.parentNode;t&&t.removeChild(e);},createElement:(e,t,n,l)=>{let r="svg"===t?i5.createElementNS("http://www.w3.org/2000/svg",e):"mathml"===t?i5.createElementNS("http://www.w3.org/1998/Math/MathML",e):n?i5.createElement(e,{is:n}):i5.createElement(e);return "select"===e&&l&&null!=l.multiple&&r.setAttribute("multiple",l.multiple),r},createText:e=>i5.createTextNode(e),createComment:e=>i5.createComment(e),setText:(e,t)=>{e.nodeValue=t;},setElementText:(e,t)=>{e.textContent=t;},parentNode:e=>e.parentNode,nextSibling:e=>e.nextSibling,querySelector:e=>i5.querySelector(e),setScopeId(e,t){e.setAttribute(t,"");},insertStaticContent(e,t,n,l,r,i){let o=n?n.previousSibling:t.lastChild;if(r&&(r===i||r.nextSibling))for(;t.insertBefore(r.cloneNode(true),n),r!==i&&(r=r.nextSibling););else {i9.innerHTML=i3("svg"===l?`<svg>${e}</svg>`:"mathml"===l?`<math>${e}</math>`:e);let r=i9.content;if("svg"===l||"mathml"===l){let e=r.firstChild;for(;e.firstChild;)r.appendChild(e.firstChild);r.removeChild(e);}t.insertBefore(r,n);}return [o?o.nextSibling:t.firstChild,n?n.previousSibling:t.lastChild]}},oe="transition",ot="animation",on=Symbol("_vtc"),ol={name:String,type:String,css:{type:Boolean,default:true},duration:[String,Number,Object],enterFromClass:String,enterActiveClass:String,enterToClass:String,appearFromClass:String,appearActiveClass:String,appearToClass:String,leaveFromClass:String,leaveActiveClass:String,leaveToClass:String},or=S({},nD,ol);((e=(e,{slots:t})=>iz(nB,oa(e),t)).displayName="Transition",e.props=or,e);let oo=(e,t=[])=>{k(e)?e.forEach(e=>e(...t)):e&&e(...t);},os=e=>!!e&&(k(e)?e.some(e=>e.length>1):e.length>1);function oa(e){let t={};for(let n in e)n in ol||(t[n]=e[n]);if(false===e.css)return t;let{name:n="v",type:l,duration:r,enterFromClass:i=`${n}-enter-from`,enterActiveClass:o=`${n}-enter-active`,enterToClass:s=`${n}-enter-to`,appearFromClass:a=i,appearActiveClass:u=o,appearToClass:c=s,leaveFromClass:f=`${n}-leave-from`,leaveActiveClass:d=`${n}-leave-active`,leaveToClass:p=`${n}-leave-to`}=e,h=function(e){if(null==e)return null;{if(R(e))return [function(e){return K(e)}(e.enter),function(e){return K(e)}(e.leave)];let t=function(e){return K(e)}(e);return [t,t]}}(r),g=h&&h[0],v=h&&h[1],{onBeforeEnter:m,onEnter:_,onEnterCancelled:y,onLeave:b,onLeaveCancelled:C,onBeforeAppear:x=m,onAppear:w=_,onAppearCancelled:k=y}=t,T=(e,t,n,l)=>{e._enterResolve=void 0,e._enterCancelled=l,oc(e,t?c:s),oc(e,t?u:o),n&&n();},E=(e,t)=>{e._leaveResolve=void 0,e._isLeaving=false,oc(e,f),oc(e,p),oc(e,d),t&&t();},A=e=>(t,n)=>{let r=e?w:_,o=()=>{t._enterResolve===o&&T(t,e,n);};t._enterResolve=o,oo(r,[t,o]),of(()=>{oc(t,e?a:i),t._enterResolve===o&&(ou(t,e?c:s),os(r)||op(t,l,g,o));});};return S(t,{onBeforeEnter(e){oo(m,[e]),ou(e,i),ou(e,o);},onBeforeAppear(e){oo(x,[e]),ou(e,a),ou(e,u);},onEnter:A(false),onAppear:A(true),onLeave(e,t){e._isLeaving=true;let n=()=>{e._leaveResolve===n&&E(e,t);};e._leaveResolve=n,ou(e,f),e._enterCancelled?(ou(e,d),om(e)):(om(e),ou(e,d)),of(()=>{e._leaveResolve===n&&(oc(e,f),ou(e,p),os(b)||op(e,l,v,n));}),oo(b,[e,n]);},onEnterCancelled(e){T(e,false,void 0,true),oo(y,[e]);},onAppearCancelled(e){T(e,true,void 0,true),oo(k,[e]);},onLeaveCancelled(e){E(e),oo(C,[e]);}})}function ou(e,t){t.split(/\s+/).forEach(t=>t&&e.classList.add(t)),(e[on]||(e[on]=new Set)).add(t);}function oc(e,t){t.split(/\s+/).forEach(t=>t&&e.classList.remove(t));let n=e[on];n&&(n.delete(t),n.size||(e[on]=void 0));}function of(e){requestAnimationFrame(()=>{requestAnimationFrame(e);});}let od=0;function op(e,t,n,l){let r=e._endId=++od,i=()=>{r===e._endId&&l();};if(null!=n)return setTimeout(i,n);let{type:o,timeout:s,propCount:a}=oh(e,t);if(!o)return l();let u=o+"end",c=0,f=()=>{e.removeEventListener(u,d),i();},d=t=>{t.target===e&&++c>=a&&f();};setTimeout(()=>{c<a&&f();},s+1),e.addEventListener(u,d);}function oh(e,t){let n=window.getComputedStyle(e),l=e=>(n[e]||"").split(", "),r=l(`${oe}Delay`),i=l(`${oe}Duration`),o=og(r,i),s=l(`${ot}Delay`),a=l(`${ot}Duration`),u=og(s,a),c=null,f=0,d=0;t===oe?o>0&&(c=oe,f=o,d=i.length):t===ot?u>0&&(c=ot,f=u,d=a.length):d=(c=(f=Math.max(o,u))>0?o>u?oe:ot:null)?c===oe?i.length:a.length:0;let p=c===oe&&/\b(?:transform|all)(?:,|$)/.test(l(`${oe}Property`).toString());return {type:c,timeout:f,propCount:d,hasTransform:p}}function og(e,t){for(;e.length<t.length;)e=e.concat(e);return Math.max(...t.map((t,n)=>ov(t)+ov(e[n])))}function ov(e){return "auto"===e?0:1e3*Number(e.slice(0,-1).replace(",","."))}function om(e){return (e?e.ownerDocument:document).body.offsetHeight}let o_=Symbol("_vod"),oy=Symbol("_vsh");let oC=Symbol("");let oR=/(?:^|;)\s*display\s*:/,oO=/\s*!important$/;function oN(e,t,n){if(k(n))n.forEach(n=>oN(e,t,n));else if(null==n&&(n=""),t.startsWith("--"))oO.test(n)?e.setProperty(t,n.replace(oO,""),"important"):e.setProperty(t,n);else {let l=function(e,t){let n=oM[t];if(n)return n;let l=j(t);if("filter"!==l&&l in e)return oM[t]=l;l=D(l);for(let n=0;n<oP.length;n++){let r=oP[n]+l;if(r in e)return oM[t]=r}return t}(e,t);oO.test(n)?e.setProperty(V(l),n.replace(oO,""),"important"):e[l]=n;}}let oP=["Webkit","Moz","ms"],oM={},oL="http://www.w3.org/1999/xlink";function oI(e,t,n,l,r,i=ee(t)){if(l&&t.startsWith("xlink:"))null==n?e.removeAttributeNS(oL,t.slice(6,t.length)):e.setAttributeNS(oL,t,n);else null==n||i&&!(n||""===n)?e.removeAttribute(t):e.setAttribute(t,i?"":A(n)?String(n):n);}function oj(e,t,n,l,r){if("innerHTML"===t||"textContent"===t){null!=n&&(e[t]="innerHTML"===t?i3(n):n);return}let i=e.tagName;if("value"===t&&"PROGRESS"!==i&&!i.includes("-")){let l="OPTION"===i?e.getAttribute("value")||"":e.value,r=null==n?"checkbox"===e.type?"on":"":String(n);l===r&&"_value"in e||(e.value=r),null==n&&e.removeAttribute(t),e._value=n;return}let o=false;if(""===n||null==n){let l=typeof e[t];if("boolean"===l){var s;n=!!(s=n)||""===s;}else null==n&&"string"===l?(n="",o=true):"number"===l&&(n=0,o=true);}try{e[t]=n;}catch(e){}o&&e.removeAttribute(r||t);}function oF(e,t,n,l){e.addEventListener(t,n,l);}let oV=Symbol("_vei"),oD=/(Once|Passive|Capture)$/,oU=/^on:?(?:Once|Passive|Capture)$/,oB=0,o$=Promise.resolve(),oH=e=>111===e.charCodeAt(0)&&110===e.charCodeAt(1)&&e.charCodeAt(2)>96&&123>e.charCodeAt(2),oW=(e,t,n,l,r,i)=>{let o="svg"===r;if("class"===t){var s;let t;s=l,(t=e[on])&&(s=(s?[s,...t]:[...t]).join(" ")),null==s?e.removeAttribute("class"):o?e.setAttribute("class",s):e.className=s;}else "style"===t?function(e,t,n){let l=e.style,r=E(n),i=false;if(n&&!r){if(t)if(E(t))for(let e of t.split(";")){let t=e.slice(0,e.indexOf(":")).trim();null==n[t]&&oN(l,t,"");}else for(let e in t)null==n[e]&&oN(l,e,"");for(let r in n){var o,s,a,u;"display"===r&&(i=true);let c=n[r];null!=c?(o=e,s=r,a=!E(t)&&t?t[r]:void 0,u=c,"TEXTAREA"===o.tagName&&("width"===s||"height"===s)&&E(u)&&a===u||oN(l,r,c)):oN(l,r,"");}}else if(r){if(t!==n){let e=l[oC];e&&(n+=";"+e),l.cssText=n,i=oR.test(n);}}else t&&e.removeAttribute("style");o_ in e&&(r&&t===n||(e[o_]=i?l.display:""),e[oy]&&(l.display="none"));}(e,n,l):y(t)?b(t)||function(e,t,n,l=null){let r=e[oV]||(e[oV]={}),i=r[t];if(n&&i)i.value=n;else {let[a,u]=function(e){let t,n;for(;(n=e.match(oD))&&!oU.test(e);)t||(t={}),e=e.slice(0,e.length-n[1].length),t[n[1].toLowerCase()]=true;return [":"===e[2]?e.slice(3):V(e.slice(2)),t]}(t);if(n){var o,s;let i;oF(e,a,r[t]=(o=n,s=l,(i=e=>{if(e._vts){if(e._vts<=i.attached)return}else e._vts=Date.now();let t=i.value;if(k(t)){let n=e.stopImmediatePropagation;e.stopImmediatePropagation=()=>{n.call(e),e._stopped=true;};let l=t.slice(),r=[e];for(let t=0;t<l.length&&!e._stopped;t++){let e=l[t];e&&tZ(e,s,5,r);}}else tZ(t,s,5,[e]);}).value=o,i.attached=oB||(o$.then(()=>oB=0),oB=Date.now()),i),u);}else i&&(e.removeEventListener(a,i,u),r[t]=void 0);}}(e,t,l,i):("."===t[0]?(t=t.slice(1),0):"^"===t[0]?(t=t.slice(1),1):!function(e,t,n,l){if(l)return !!("innerHTML"===t||"textContent"===t||t in e&&oH(t)&&T(n));if("spellcheck"===t||"draggable"===t||"translate"===t||"autocorrect"===t||"sandbox"===t&&"IFRAME"===e.tagName||"form"===t||"list"===t&&"INPUT"===e.tagName||"type"===t&&"TEXTAREA"===e.tagName)return  false;if("width"===t||"height"===t){let t=e.tagName;if("IMG"===t||"VIDEO"===t||"CANVAS"===t||"SOURCE"===t)return  false}return !(oH(t)&&E(n))&&t in e}(e,t,l,o))?e._isVueCE&&(function(e,t){let n=e._def.props;if(!n)return  false;let l=j(t);return Array.isArray(n)?n.some(e=>j(e)===l):Object.keys(n).some(e=>j(e)===l)}(e,t)||e._def.__asyncLoader&&(/[A-Z]/.test(t)||!E(l)))?oj(e,j(t),l,i,t):("true-value"===t?e._trueValue=l:"false-value"===t&&(e._falseValue=l),oI(e,t,l,o)):(oj(e,t,l),e.tagName.includes("-")||"value"!==t&&"checked"!==t&&"selected"!==t||oI(e,t,l,o,i,"value"!==t));};let oQ=new WeakMap,o0=new WeakMap,o1=Symbol("_moveCb"),o2=Symbol("_enterCb"),o6=new WeakMap;(t={name:"TransitionGroup",props:S({},or,{tag:String,moveClass:String}),setup(e,{slots:t}){let n,l,r,i,o=iO(),s=nF(),a=()=>(void 0===i&&(i=n.length>0&&function(e,t,n){let l=e.cloneNode(),r=e[on];r&&r.forEach(e=>{e.split(/\s+/).forEach(e=>e&&l.classList.remove(e));}),n.split(/\s+/).forEach(e=>e&&l.classList.add(e)),l.style.display="none";let i=1===t.nodeType?t:t.parentNode;i.appendChild(l);let{hasTransform:o}=oh(l);return i.removeChild(l),o}(n[0].el,o.vnode.el,o3(e))),i);return lk(()=>{var t,l;let i;if(o6.delete(o),!a()){n=[],r=void 0;return}let s=o3(e);n.forEach(o4);let u=r&&(t=r,l=o.vnode.el,(i=t.find(e=>e.willMove()&&e.item.contains(l)))&&o9(i.item,i));r=void 0,n.forEach(e=>{var t,n;return t=e,n=u,void o0.set(t,o9(t.el,n))});let c=n.filter(o5);om(o.vnode.el),c.forEach(e=>{let t=e.el,n=t.style;ou(t,s),n.transform=n.webkitTransform=n.transitionDuration="";let l=t[o1]=e=>{(!e||e.target===t)&&(!e||e.propertyName.endsWith("transform"))&&(t.removeEventListener("transitionend",l),t[o1]=null,oc(t,s));};t.addEventListener("transitionend",l);}),n=[];}),()=>{let u=tb(e),c=oa(u),f=u.tag||r8;if(n=[],i=void 0,l)for(let e=0;e<l.length;e++){let t=l[e];t.el&&t.el instanceof Element&&!t.el[oy]&&(n.push(t),nz(t,nH(t,c,s,o)),oQ.set(t,o9(t.el)));}l=t.default?nq(t.default()):[];for(let e=0;e<l.length;e++){let t=l[e];null!=t.key&&nz(t,nH(t,c,s,o));}return n.length&&(r=function(e){let t;for(let n=e.parent;n;n=n.parent){let l=o6.get(n);if(l){let r=function(e,t){let n=1===e.nodeType?e:e.parentNode;for(;t&&t.parentNode!==n;)t=t.parentNode;if(t&&1===t.nodeType)return t}(n.vnode.el,e.vnode.el);r&&(t||(t=[])).push(S(o9(r),{item:r,willMove:l}));}}return t}(o),o6.set(o,a)),ig(f,null,l)}}},delete t.props.mode,t);function o4(e){let t=e.el;t[o1]&&t[o1](),t[o2]&&t[o2]();}function o3(e){return e.moveClass||`${e.name||"v"}-move`}function o5(e){let t=oQ.get(e),n=o0.get(e),l=t.left-n.left,r=t.top-n.top;if(l||r){let t=e.el,n=t.style,i=t.getBoundingClientRect(),o=1,s=1;return t.offsetWidth&&(o=i.width/t.offsetWidth),t.offsetHeight&&(s=i.height/t.offsetHeight),Number.isFinite(o)&&0!==o||(o=1),Number.isFinite(s)&&0!==s||(s=1),.01>Math.abs(o-1)&&(o=1),.01>Math.abs(s-1)&&(s=1),n.transform=n.webkitTransform=`translate(${l/o}px,${r/s}px)`,n.transitionDuration="0s",e}}function o9(e,t){let n=e.getBoundingClientRect();return {left:n.left-(t?t.left:0),top:n.top-(t?t.top:0)}}let o7=e=>{let t=e.props["onUpdate:modelValue"]||false;return k(t)?e=>$(t,e):t};function se(e){e.target.composing=true;}function st(e){let t=e.target;t.composing&&(t.composing=false,t.dispatchEvent(new Event("input")));}let sn=Symbol("_assign"),sl=Symbol("_initialValue");function sr(e,t,n){return t&&(e=e.trim()),n&&(e=W(e)),e}let si={created(e,{modifiers:{lazy:t,trim:n,number:l}},r){e.parentNode&&("text"===e.type?e[sl]=e.defaultValue.replace(/[\r\n]/g,""):"textarea"===e.type&&(e[sl]=e.defaultValue.replace(/\r\n?/g,`
`))),e[sn]=o7(r);let i=l||r.props&&"number"===r.props.type;oF(e,t?"change":"input",t=>{t.target.composing||e[sn](sr(e.value,n,i));}),(n||i)&&oF(e,"change",()=>{e.value=sr(e.value,n,i);}),t||(oF(e,"compositionstart",se),oF(e,"compositionend",st),oF(e,"change",st));},mounted(e,{value:t,modifiers:{trim:n,number:l}}){let r=e[sl];delete e[sl],void 0!==r&&("text"===e.type||"textarea"===e.type)&&e.value!==r?e[sn](sr(e.value,n,l)):e.value=null==t?"":t;},beforeUpdate(e,{value:t,oldValue:n,modifiers:{lazy:l,trim:r,number:i}},o){if(e[sn]=o7(o),e.composing)return;let s=(i||"number"===e.type)&&!/^0\d/.test(e.value)?W(e.value):e.value,a=null==t?"":t;if(s===a)return;let u=e.getRootNode();(u instanceof Document||u instanceof ShadowRoot)&&u.activeElement===e&&"range"!==e.type&&(l&&t===n||r&&e.value.trim()===a)||(e.value=a);}};let su={deep:true,created(e,{value:t,modifiers:{number:n}},l){e._modelValue=t,oF(e,"change",()=>{let t,l=Array.prototype.filter.call(e.options,e=>e.selected).map(e=>n?W(sf(e)):sf(e)),r=e.multiple,i=r?"[object Set]"===(t=e._modelValue,N.call(t))?new Set(l):l:l[0],o=e._pendingValue=[r,r?k(i)?l.slice():l:i];try{e[sn](i);}finally{t3(()=>{e._pendingValue===o&&(e._pendingValue=void 0);});}}),e[sn]=o7(l);},mounted(e,{value:t,modifiers:{number:n}}){sc(e,t,n);},beforeUpdate(e,{value:t},n){e._modelValue=t,e[sn]=o7(n);},updated(e,{value:t,modifiers:{number:n}}){let l=e._pendingValue;e._pendingValue=void 0,l&&l[0]===e.multiple&&function(e,t,n){let l;if(!n||k(e))return ei(e,t);if("[object Set]"===(l=e,N.call(l))){if(e.size!==t.length)return  false;for(let n of t)if(!e.has(n))return  false;return  true}return  false}(t,l[1],l[0])||sc(e,t,n);}};function sc(e,t,n=false){let l,r=e.multiple,i=k(t);if(!r||i||"[object Set]"===(l=t,N.call(l))){for(let l=0,o=e.options.length;l<o;l++){let o=e.options[l],s=sf(o);if(r)if(i){let e=typeof s;"string"===e||"number"===e?o.selected=t.some(e=>String(e)===String(s)):o.selected=eo(t,s)>-1;}else o.selected=t.has(s)||n&&"string"==typeof s&&t.has(W(s));else if(ei(sf(o),t)){e.selectedIndex!==l&&(e.selectedIndex=l);return}}r||-1===e.selectedIndex||(e.selectedIndex=-1);}}function sf(e){return "_value"in e?e._value:e.value}let sv=["ctrl","shift","alt","meta"],sm={stop:e=>e.stopPropagation(),prevent:e=>e.preventDefault(),self:e=>e.target!==e.currentTarget,ctrl:e=>!e.ctrlKey,shift:e=>!e.shiftKey,alt:e=>!e.altKey,meta:e=>!e.metaKey,left:e=>"button"in e&&0!==e.button,middle:e=>"button"in e&&1!==e.button,right:e=>"button"in e&&2!==e.button,exact:(e,t)=>sv.some(n=>e[`${n}Key`]&&!t.includes(n))},s_=(e,t)=>{if(!e)return e;let n=e._withMods||(e._withMods={}),l=t.join(".");return n[l]||(n[l]=(n,...l)=>{for(let e=0;e<t.length;e++){let l=sm[t[e]];if(l&&l(n,t))return}return e(n,...l)})},sy={esc:"escape",space:" ",up:"arrow-up",left:"arrow-left",right:"arrow-right",down:"arrow-down",delete:"backspace"},sb=(e,t)=>{let n=e._withKeys||(e._withKeys={}),l=t.join("."),r=n[l];if(r)return r;let i=t.some(e=>"left"===e||"right"===e);return n[l]=n=>{if(!("key"in n))return i?e(n):void 0;let l=V(n.key);if(t.some(e=>e===l||sy[e]===l))return e(n)}},sS=S({patchProp:oW},i7);let sT=(...e)=>{let t=(f||(f=rV(sS))).createApp(...e),{mount:n}=t;return t.mount=e=>{let l=sR(e);if(!l)return;let r=t._component;T(r)||r.render||r.template||(r.template=l.innerHTML),1===l.nodeType&&(l.textContent="");let i=n(l,false,sA(l));return l instanceof Element&&(l.removeAttribute("v-cloak"),l.setAttribute("data-v-app","")),i},t};function sA(e){return e instanceof SVGElement?"svg":"function"==typeof MathMLElement&&e instanceof MathMLElement?"mathml":void 0}function sR(e){return E(e)?document.querySelector(e):e}

const _hoisted_1$i = { class: "aia-action__head" };
const _hoisted_2$h = { class: "aia-action__badge" };
const _hoisted_3$h = {
  key: 0,
  class: "aia-action__context"
};
const _hoisted_4$f = {
  key: 0,
  class: "aia-action__target"
};
const _hoisted_5$c = {
  key: 1,
  class: "aia-action__subtitle"
};
const _hoisted_6$8 = {
  key: 2,
  class: "aia-action__args aia-action__context-fields"
};
const _hoisted_7$8 = {
  key: 1,
  class: "aia-action__args"
};
const _hoisted_8$8 = { class: "aia-action__buttons" };
const _hoisted_9$6 = ["disabled"];
const _hoisted_10$5 = ["disabled"];


var ActionCard = {
  __name: 'ActionCard',
  props: {
  action: { type: Object, required: true },
  disabled: { type: Boolean, default: false },
},
  emits: ['decide'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;

const decided = tk(false);

const labelMap = iK(() => {
  const map = {};
  for (const field of props.action.fields || []) {
    map[field.key] = field.label || field.key;
  }
  return map
});

const rows = iK(() =>
  Object.entries(props.action.args || {}).map(([key, value]) => [
    labelMap.value[key] || key,
    value,
  ]),
);

const riskLabel = iK(() => {
  if (props.action.risk === 'high') return '高危'
  if (props.action.risk === 'medium') return '写操作'
  return '低风险'
});

function formatValue(value) {
  if (value === null || value === undefined || value === '') return '（空）'
  if (typeof value === 'object') return JSON.stringify(value, null, 2)
  return String(value)
}

function choose(approved) {
  if (decided.value) return
  decided.value = true;
  emit('decide', { action: props.action, approved });
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: Y(['aia-action', __props.action.risk === 'high' ? 'is-danger' : ''])
  }, [
    ih("div", _hoisted_1$i, [
      ih("span", _hoisted_2$h, eu(riskLabel.value), 1 /* TEXT */),
      ih("strong", null, eu(__props.action.title), 1 /* TEXT */)
    ]),
    (__props.action.context)
      ? (ie(), io("div", _hoisted_3$h, [
          (__props.action.context.title)
            ? (ie(), io("div", _hoisted_4$f, eu(__props.action.context.title), 1 /* TEXT */))
            : ib("v-if", true),
          (__props.action.context.subtitle)
            ? (ie(), io("div", _hoisted_5$c, eu(__props.action.context.subtitle), 1 /* TEXT */))
            : ib("v-if", true),
          (__props.action.context.fields && __props.action.context.fields.length)
            ? (ie(), io("table", _hoisted_6$8, [
                ih("tbody", null, [
                  (ie(true), io(r8, null, lD(__props.action.context.fields, (field) => {
                    return (ie(), io("tr", {
                      key: field.key
                    }, [
                      ih("th", null, eu(field.label), 1 /* TEXT */),
                      ih("td", null, [
                        ih("pre", null, eu(formatValue(field.value)), 1 /* TEXT */)
                      ])
                    ]))
                  }), 128 /* KEYED_FRAGMENT */))
                ])
              ]))
            : ib("v-if", true)
        ]))
      : ib("v-if", true),
    _cache[2] || (_cache[2] = ih("p", { class: "aia-action__hint" }, "请核对要执行的操作，确认后才会真正执行：", -1 /* CACHED */)),
    (rows.value.length)
      ? (ie(), io("table", _hoisted_7$8, [
          ih("tbody", null, [
            (ie(true), io(r8, null, lD(rows.value, ([label, value]) => {
              return (ie(), io("tr", { key: label }, [
                ih("th", null, eu(label), 1 /* TEXT */),
                ih("td", null, [
                  ih("pre", null, eu(formatValue(value)), 1 /* TEXT */)
                ])
              ]))
            }), 128 /* KEYED_FRAGMENT */))
          ])
        ]))
      : ib("v-if", true),
    ih("div", _hoisted_8$8, [
      ih("button", {
        class: "aia-btn aia-btn--primary",
        type: "button",
        disabled: decided.value || __props.disabled,
        onClick: _cache[0] || (_cache[0] = $event => (choose(true)))
      }, " 确认执行 ", 8 /* PROPS */, _hoisted_9$6),
      ih("button", {
        class: "aia-btn",
        type: "button",
        disabled: decided.value || __props.disabled,
        onClick: _cache[1] || (_cache[1] = $event => (choose(false)))
      }, " 取消 ", 8 /* PROPS */, _hoisted_10$5)
    ])
  ], 2 /* CLASS */))
}
}

};

const _hoisted_1$h = { class: "aia-caps" };
const _hoisted_2$g = { class: "aia-caps__head" };
const _hoisted_3$g = { class: "aia-caps__module" };
const _hoisted_4$e = { class: "aia-caps__title" };


var CapabilityCard = {
  __name: 'CapabilityCard',
  props: {
  groups: { type: Array, required: true },
  scope: { type: String, default: 'assistant' },
},
  setup(__props) {



return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$h, [
    ih("div", _hoisted_2$g, eu(__props.scope === 'assistant' ? '我可以帮你执行这些操作' : '后台现有功能'), 1 /* TEXT */),
    (ie(true), io(r8, null, lD(__props.groups, (group) => {
      return (ie(), io("div", {
        key: group.module,
        class: "aia-caps__group"
      }, [
        ih("div", _hoisted_3$g, eu(group.module), 1 /* TEXT */),
        ih("ul", null, [
          (ie(true), io(r8, null, lD(group.tools, (tool) => {
            return (ie(), io("li", {
              key: tool.name
            }, [
              ih("span", {
                class: Y(['aia-tag', tool.kind === 'query' ? 'is-query' : 'is-action'])
              }, eu(tool.kind_label), 3 /* TEXT, CLASS */),
              ih("span", _hoisted_4$e, eu(tool.title), 1 /* TEXT */)
            ]))
          }), 128 /* KEYED_FRAGMENT */))
        ])
      ]))
    }), 128 /* KEYED_FRAGMENT */))
  ]))
}
}

};

/**
 * 极简 Markdown 渲染。
 *
 * 只支持对话里真正会用到的语法：粗体、斜体、行内代码、无序/有序列表、引用、链接。
 * 不支持标题、表格、代码块——数据用卡片展示，不需要。
 *
 * 安全策略：先整体转义 HTML，再套自己的标签，所以模型输出里带 <script> 也只会变成文本。
 */

const ESCAPES = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
};

function escapeHtml(text) {
  return String(text ?? '').replace(/[&<>"']/g, (ch) => ESCAPES[ch])
}

function renderInline(text) {
  let out = escapeHtml(text);

  out = out.replace(/`([^`]+)`/g, '<code>$1</code>');
  out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  out = out.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>');
  out = out.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>',
  );
  return out
}

function renderMarkdown(source) {
  const lines = String(source ?? '').split('\n');
  const html = [];
  let list = '';
  let paragraph = [];

  const flushParagraph = () => {
    if (!paragraph.length) return
    html.push(`<p>${paragraph.map(renderInline).join('<br>')}</p>`);
    paragraph = [];
  };

  const closeList = () => {
    if (!list) return
    html.push(`</${list}>`);
    list = '';
  };

  for (const raw of lines) {
    const line = raw.replace(/\s+$/, '');

    if (!line.trim()) {
      flushParagraph();
      closeList();
      continue
    }

    const unordered = line.match(/^\s*[-*+]\s+(.*)$/);
    if (unordered) {
      flushParagraph();
      if (list !== 'ul') {
        closeList();
        html.push('<ul>');
        list = 'ul';
      }
      html.push(`<li>${renderInline(unordered[1])}</li>`);
      continue
    }

    const ordered = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (ordered) {
      flushParagraph();
      if (list !== 'ol') {
        closeList();
        html.push('<ol>');
        list = 'ol';
      }
      html.push(`<li>${renderInline(ordered[1])}</li>`);
      continue
    }

    if (line.startsWith('> ')) {
      flushParagraph();
      closeList();
      html.push(`<blockquote>${renderInline(line.slice(2))}</blockquote>`);
      continue
    }

    closeList();
    paragraph.push(line);
  }

  flushParagraph();
  closeList();
  return html.join('')
}

const _hoisted_1$g = { class: "aia-card" };
const _hoisted_2$f = { class: "aia-card__head" };
const _hoisted_3$f = { class: "aia-card__meta" };
const _hoisted_4$d = ["href"];
const _hoisted_5$b = {
  key: 0,
  class: "aia-diff"
};
const _hoisted_6$7 = { class: "old" };
const _hoisted_7$7 = { class: "new" };
const _hoisted_8$7 = {
  key: 1,
  class: "aia-card__empty"
};


var DiffCard = {
  __name: 'DiffCard',
  props: {
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
  changes: { type: Array, default: () => [] },
  admin_url: { type: String, default: '' },
},
  setup(__props) {



return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$g, [
    ih("header", _hoisted_2$f, [
      ih("span", null, [
        ih("strong", null, eu(__props.title), 1 /* TEXT */),
        ih("span", _hoisted_3$f, eu(__props.subtitle) + " · 已修改 " + eu(__props.changes.length) + " 个字段", 1 /* TEXT */)
      ]),
      (__props.admin_url)
        ? (ie(), io("a", {
            key: 0,
            class: "aia-card__link",
            href: __props.admin_url,
            target: "_blank",
            rel: "noopener"
          }, " 在后台查看 ↗ ", 8 /* PROPS */, _hoisted_4$d))
        : ib("v-if", true)
    ]),
    (__props.changes.length)
      ? (ie(), io("table", _hoisted_5$b, [
          ih("tbody", null, [
            (ie(true), io(r8, null, lD(__props.changes, (change) => {
              return (ie(), io("tr", {
                key: change.label
              }, [
                ih("th", null, eu(change.label), 1 /* TEXT */),
                ih("td", _hoisted_6$7, eu(change.before), 1 /* TEXT */),
                _cache[0] || (_cache[0] = ih("td", { class: "arrow" }, "→", -1 /* CACHED */)),
                ih("td", _hoisted_7$7, eu(change.after), 1 /* TEXT */)
              ]))
            }), 128 /* KEYED_FRAGMENT */))
          ])
        ]))
      : (ie(), io("div", _hoisted_8$7, "没有字段发生变化"))
  ]))
}
}

};

const _hoisted_1$f = { class: "aia-card" };
const _hoisted_2$e = { class: "aia-card__head" };
const _hoisted_3$e = {
  key: 0,
  class: "aia-card__meta"
};
const _hoisted_4$c = ["href"];
const _hoisted_5$a = { class: "aia-fields" };


var EntityDetailCard = {
  __name: 'EntityDetailCard',
  props: {
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
  fields: { type: Array, default: () => [] },
  admin_url: { type: String, default: '' },
},
  setup(__props) {



return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$f, [
    ih("header", _hoisted_2$e, [
      ih("span", null, [
        ih("strong", null, eu(__props.title), 1 /* TEXT */),
        (__props.subtitle)
          ? (ie(), io("span", _hoisted_3$e, eu(__props.subtitle), 1 /* TEXT */))
          : ib("v-if", true)
      ]),
      (__props.admin_url)
        ? (ie(), io("a", {
            key: 0,
            class: "aia-card__link",
            href: __props.admin_url,
            target: "_blank",
            rel: "noopener"
          }, " 在后台打开 ↗ ", 8 /* PROPS */, _hoisted_4$c))
        : ib("v-if", true)
    ]),
    ih("dl", _hoisted_5$a, [
      (ie(true), io(r8, null, lD(__props.fields, (field) => {
        return (ie(), io(r8, {
          key: field.key
        }, [
          ih("dt", null, eu(field.label), 1 /* TEXT */),
          ih("dd", null, eu(field.value), 1 /* TEXT */)
        ], 64 /* STABLE_FRAGMENT */))
      }), 128 /* KEYED_FRAGMENT */))
    ])
  ]))
}
}

};

const _hoisted_1$e = { class: "aia-card" };
const _hoisted_2$d = { class: "aia-card__head" };
const _hoisted_3$d = { class: "aia-card__meta" };
const _hoisted_4$b = ["href"];
const _hoisted_5$9 = {
  key: 0,
  class: "aia-card__scroll"
};
const _hoisted_6$6 = { class: "aia-table" };
const _hoisted_7$6 = {
  key: 1,
  class: "aia-card__empty"
};
const _hoisted_8$6 = {
  key: 2,
  class: "aia-card__foot"
};


var EntityTableCard = {
  __name: 'EntityTableCard',
  props: {
  title: { type: String, default: '' },
  model: { type: String, default: '' },
  count: { type: Number, default: 0 },
  page: { type: Number, default: 1 },
  pages: { type: Number, default: 1 },
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  admin_url: { type: String, default: '' },
},
  setup(__props) {



return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$e, [
    ih("header", _hoisted_2$d, [
      ih("span", null, [
        ih("strong", null, eu(__props.title), 1 /* TEXT */),
        ih("span", _hoisted_3$d, eu(__props.model) + " · 共 " + eu(__props.count) + " 条", 1 /* TEXT */)
      ]),
      (__props.admin_url)
        ? (ie(), io("a", {
            key: 0,
            class: "aia-card__link",
            href: __props.admin_url,
            target: "_blank",
            rel: "noopener"
          }, " 在后台打开 ↗ ", 8 /* PROPS */, _hoisted_4$b))
        : ib("v-if", true)
    ]),
    (__props.rows.length)
      ? (ie(), io("div", _hoisted_5$9, [
          ih("table", _hoisted_6$6, [
            ih("thead", null, [
              ih("tr", null, [
                (ie(true), io(r8, null, lD(__props.columns, (col) => {
                  return (ie(), io("th", {
                    key: col.key
                  }, eu(col.label), 1 /* TEXT */))
                }), 128 /* KEYED_FRAGMENT */))
              ])
            ]),
            ih("tbody", null, [
              (ie(true), io(r8, null, lD(__props.rows, (row) => {
                return (ie(), io("tr", {
                  key: row.id
                }, [
                  (ie(true), io(r8, null, lD(__props.columns, (col) => {
                    return (ie(), io("td", {
                      key: col.key
                    }, eu(row.cells[col.key]), 1 /* TEXT */))
                  }), 128 /* KEYED_FRAGMENT */))
                ]))
              }), 128 /* KEYED_FRAGMENT */))
            ])
          ])
        ]))
      : (ie(), io("div", _hoisted_7$6, "没有匹配的记录")),
    (__props.pages > 1)
      ? (ie(), io("footer", _hoisted_8$6, "第 " + eu(__props.page) + " / " + eu(__props.pages) + " 页", 1 /* TEXT */))
      : ib("v-if", true)
  ]))
}
}

};

const _hoisted_1$d = { class: "aia-raw" };


var RawJsonCard = {
  __name: 'RawJsonCard',
  props: {
  data: { type: Object, default: () => ({}) },
},
  setup(__props) {

const props = __props;

const text = iK(() => JSON.stringify(props.data, null, 2));

return (_ctx, _cache) => {
  return (ie(), io("details", _hoisted_1$d, [
    _cache[0] || (_cache[0] = ih("summary", null, "原始数据", -1 /* CACHED */)),
    ih("pre", null, eu(text.value), 1 /* TEXT */)
  ]))
}
}

};

const _hoisted_1$c = { class: "aia-result__icon" };
const _hoisted_2$c = { class: "aia-result__body" };
const _hoisted_3$c = { class: "aia-result__title" };
const _hoisted_4$a = { class: "aia-result__hint" };
const _hoisted_5$8 = ["href"];


var ResultCard = {
  __name: 'ResultCard',
  props: {
  title: { type: String, default: '' },
  object_label: { type: String, default: '' },
  model: { type: String, default: '' },
  affected: { type: Number, default: null },
  admin_url: { type: String, default: '' },
  tone: { type: String, default: 'action' },
},
  setup(__props) {

const props = __props;

const icon = iK(() => {
  if (props.tone === 'created') return '✓'
  if (props.tone === 'deleted') return '🗑'
  return '⚡'
});

const hint = iK(() => {
  if (props.tone === 'created') return `已创建${props.model || '记录'}`
  if (props.tone === 'deleted') return `已删除${props.model || '记录'}`
  return props.affected != null ? `影响 ${props.affected} 条记录` : '已执行'
});

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: Y(['aia-result', `is-${__props.tone}`])
  }, [
    ih("span", _hoisted_1$c, eu(icon.value), 1 /* TEXT */),
    ih("div", _hoisted_2$c, [
      ih("div", _hoisted_3$c, eu(__props.object_label || __props.title), 1 /* TEXT */),
      ih("div", _hoisted_4$a, eu(hint.value), 1 /* TEXT */)
    ]),
    (__props.admin_url)
      ? (ie(), io("a", {
          key: 0,
          class: "aia-card__link",
          href: __props.admin_url,
          target: "_blank",
          rel: "noopener"
        }, " 查看 ↗ ", 8 /* PROPS */, _hoisted_5$8))
      : ib("v-if", true)
  ], 2 /* CLASS */))
}
}

};

/** 视图类型 → 组件白名单。
 *
 * 后端只会下发这里注册过的 type；未知类型退化成可折叠的 JSON，
 * 绝不渲染模型生成的 HTML。
 */

const withTone = (tone) => (props) => iz(ResultCard, { ...props, tone });

const uiRegistry = {
  'entity.table': EntityTableCard,
  'entity.detail': EntityDetailCard,
  'entity.diff': DiffCard,
  'entity.created': withTone('created'),
  'entity.deleted': withTone('deleted'),
  'entity.action': withTone('action'),
};

const _hoisted_1$b = {
  key: 0,
  class: "aia-bubble aia-bubble--user"
};
const _hoisted_2$b = {
  key: 1,
  class: "aia-bubble aia-bubble--bot"
};
const _hoisted_3$b = ["onClick"];
const _hoisted_4$9 = { class: "aia-tool__title" };
const _hoisted_5$7 = { class: "aia-tool__summary" };
const _hoisted_6$5 = {
  key: 0,
  class: "aia-tool__ms"
};
const _hoisted_7$5 = {
  key: 0,
  class: "aia-tool__args"
};
const _hoisted_8$5 = { class: "aia-tool__arg-label" };
const _hoisted_9$5 = { class: "aia-tool__arg-value" };
const _hoisted_10$4 = { key: 0 };
const _hoisted_11$3 = ["innerHTML"];
const _hoisted_12$3 = {
  key: 1,
  class: "aia-cursor"
};
const _hoisted_13$3 = {
  key: 4,
  class: "aia-inline-error"
};
const _hoisted_14$2 = {
  key: 5,
  class: "aia-msg__meta"
};


var MessageItem = {
  __name: 'MessageItem',
  props: {
  message: { type: Object, required: true },
},
  emits: ['decide'],
  setup(__props) {

const props = __props;


const rendered = iK(() => renderMarkdown(props.message.content));

const meta = iK(() => {
  const parts = [];
  const tools = props.message.tools || [];
  if (tools.length) parts.push(`${tools.length} 次调用`);
  if (props.message.elapsed) parts.push(`${props.message.elapsed.toFixed(1)}s`);
  return parts.join(' · ')
});

function toggleArgs(tool) {
  tool.expanded = !tool.expanded;
}

function fieldLabel(tool, key) {
  const field = (tool.fields || []).find((item) => item.key === key);
  return field?.label || key
}

function formatValue(value) {
  if (value === null || value === undefined || value === '') return '（空）'
  if (typeof value === 'object') return JSON.stringify(value, null, 2)
  return String(value)
}

function argRows(tool) {
  return Object.entries(tool.args || {}).map(([key, value]) => ({
    key,
    label: fieldLabel(tool, key),
    value: formatValue(value),
  }))
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: Y(['aia-msg', `aia-msg--${__props.message.role}`])
  }, [
    (__props.message.role === 'user')
      ? (ie(), io("div", _hoisted_1$b, eu(__props.message.content), 1 /* TEXT */))
      : (ie(), io("div", _hoisted_2$b, [
          (ie(true), io(r8, null, lD(__props.message.tools, (tool) => {
            return (ie(), io("div", {
              key: tool.callId,
              class: Y(['aia-tool', tool.status === 'failed' ? 'is-failed' : ''])
            }, [
              ih("div", {
                class: "aia-tool__row",
                onClick: $event => (toggleArgs(tool))
              }, [
                ih("span", {
                  class: Y(['aia-tool__dot', `is-${tool.status}`])
                }, null, 2 /* CLASS */),
                ih("span", _hoisted_4$9, eu(tool.title), 1 /* TEXT */),
                ih("span", _hoisted_5$7, eu(tool.summary || '执行中…'), 1 /* TEXT */),
                (tool.latencyMs)
                  ? (ie(), io("span", _hoisted_6$5, eu(tool.latencyMs) + "ms", 1 /* TEXT */))
                  : ib("v-if", true)
              ], 8 /* PROPS */, _hoisted_3$b),
              (tool.expanded)
                ? (ie(), io("div", _hoisted_7$5, [
                    (ie(true), io(r8, null, lD(argRows(tool), (arg) => {
                      return (ie(), io("div", {
                        key: arg.key,
                        class: "aia-tool__arg"
                      }, [
                        ih("span", _hoisted_8$5, eu(arg.label), 1 /* TEXT */),
                        ih("span", _hoisted_9$5, eu(arg.value), 1 /* TEXT */)
                      ]))
                    }), 128 /* KEYED_FRAGMENT */)),
                    (!argRows(tool).length)
                      ? (ie(), io("span", _hoisted_10$4, "这次调用没有额外参数"))
                      : ib("v-if", true)
                  ]))
                : ib("v-if", true)
            ], 2 /* CLASS */))
          }), 128 /* KEYED_FRAGMENT */)),
          (ie(true), io(r8, null, lD(__props.message.uis, (ui, index) => {
            return (ie(), io(r8, { key: index }, [
              (tO(uiRegistry)[ui.type])
                ? (ie(), is(lI(tO(uiRegistry)[ui.type]), iw({
                    key: 0,
                    ref_for: true
                  }, ui.props), null, 16 /* FULL_PROPS */))
                : (ie(), is(tO(RawJsonCard), {
                    key: 1,
                    data: ui
                  }, null, 8 /* PROPS */, ["data"]))
            ], 64 /* STABLE_FRAGMENT */))
          }), 128 /* KEYED_FRAGMENT */)),
          (__props.message.content)
            ? (ie(), io("div", {
                key: 0,
                class: "aia-text",
                innerHTML: rendered.value
              }, null, 8 /* PROPS */, _hoisted_11$3))
            : ib("v-if", true),
          (__props.message.streaming)
            ? (ie(), io("span", _hoisted_12$3))
            : ib("v-if", true),
          (__props.message.capabilities && __props.message.capabilities.length)
            ? (ie(), is(CapabilityCard, {
                key: 2,
                groups: __props.message.capabilities,
                scope: __props.message.capabilityScope
              }, null, 8 /* PROPS */, ["groups", "scope"]))
            : ib("v-if", true),
          (__props.message.action)
            ? (ie(), is(ActionCard, {
                key: 3,
                action: __props.message.action,
                disabled: __props.message.action.resolved,
                onDecide: _cache[0] || (_cache[0] = $event => (_ctx.$emit('decide', $event)))
              }, null, 8 /* PROPS */, ["action", "disabled"]))
            : ib("v-if", true),
          (__props.message.error)
            ? (ie(), io("div", _hoisted_13$3, eu(__props.message.error), 1 /* TEXT */))
            : ib("v-if", true),
          (meta.value)
            ? (ie(), io("div", _hoisted_14$2, eu(meta.value), 1 /* TEXT */))
            : ib("v-if", true)
        ]))
  ], 2 /* CLASS */))
}
}

};

/** 与后端交互：会话 bootstrap 拿 JWT，然后走 SSE。 */

let cachedToken = null;
let expiresAt = 0;

function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : ''
}

async function ensureToken(cfg) {
  // 业务端 SPA：直接用自己的 JWT，不走 bootstrap
  if (typeof cfg.getToken === 'function') {
    const token = await cfg.getToken();
    if (token) return token
  }
  if (cfg.token) return cfg.token

  if (cachedToken && Date.now() < expiresAt) return cachedToken
  if (!cfg.bootstrapUrl) {
    throw new Error('未提供 token / getToken，也没有配置 bootstrapUrl')
  }

  const response = await fetch(cfg.bootstrapUrl, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'X-CSRFToken': csrfToken(), 'Content-Type': 'application/json' },
    body: '{}',
  });
  if (!response.ok) {
    throw new Error(`后台登录态校验失败（HTTP ${response.status}），请刷新页面后重试`)
  }
  const data = await response.json();
  cachedToken = data.access;
  const ttl = Math.max((data.expires_in || 600) - 120, 30);
  expiresAt = Date.now() + ttl * 1000;
  return cachedToken
}

function resetToken() {
  cachedToken = null;
  expiresAt = 0;
}

function dispatch(block, onEvent) {
  let event = 'message';
  const dataLines = [];
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim();
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim());
  }
  if (!dataLines.length) return
  const raw = dataLines.join('\n');
  let payload;
  try {
    payload = JSON.parse(raw);
  } catch {
    payload = { text: raw };
  }
  onEvent(event, payload);
}

async function openStream(url, body, cfg, onEvent, retried) {
  const token = await ensureToken(cfg);
  const response = await fetch(url, {
    method: 'POST',
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      'X-AI-Surface': cfg.surface || 'admin',
    },
    body: JSON.stringify(body),
  });

  if (response.status === 401 && !retried) {
    resetToken();
    // 业务端 SPA 会传 refresh：用它换新 token 再试一次
    if (typeof cfg.refresh === 'function') {
      const ok = await cfg.refresh();
      if (!ok) throw new Error('登录已过期，请重新登录')
    }
    return openStream(url, body, cfg, onEvent, true)
  }
  if (!response.ok) {
    let detail = '';
    try {
      detail = (await response.json()).detail || '';
    } catch {
      /* ignore */
    }
    throw new Error(detail || `请求失败（HTTP ${response.status}）`)
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break
    buffer += decoder.decode(value, { stream: true });
    let index = buffer.indexOf('\n\n');
    while (index >= 0) {
      const block = buffer.slice(0, index);
      buffer = buffer.slice(index + 2);
      dispatch(block, onEvent);
      index = buffer.indexOf('\n\n');
    }
  }
  if (buffer.trim()) dispatch(buffer, onEvent);
}

function chat(cfg, body, onEvent) {
  return openStream(cfg.chatUrl, body, cfg, onEvent, false)
}

function resolveActionUrl(cfg, templateKey, id) {
  return (cfg[templateKey] || '').replace('{id}', String(id))
}

function act(cfg, url, onEvent) {
  return openStream(url, {}, cfg, onEvent, false)
}

let seq = 0;
const nextId = () => ++seq;

function useChat(cfg) {
  const messages = tk([]);
  const busy = tk(false);
  const conversationId = tk(null);
  const errorText = tk('');
  const scrollHost = tk(null);

  const canSend = iK(() => !busy.value);

  function scrollToBottom() {
    t3(() => {
      const host = scrollHost.value;
      if (host) host.scrollTop = host.scrollHeight;
    });
  }

  function addMessage(role, content = '') {
    messages.value.push({
      id: nextId(),
      role,
      content,
      tools: [],
      uis: [],
      action: null,
      capabilities: null,
      capabilityScope: '',
      streaming: role === 'assistant',
      startedAt: role === 'assistant' ? Date.now() : null,
      elapsed: 0,
      error: '',
    });
    const item = messages.value[messages.value.length - 1];
    scrollToBottom();
    return item
  }

  function findTool(callId) {
    if (!callId) return null
    for (let index = messages.value.length - 1; index >= 0; index -= 1) {
      const tool = (messages.value[index].tools || []).find((item) => item.callId === callId);
      if (tool) return tool
    }
    return null
  }

  function handleEvent(item, event, data) {
    switch (event) {
      case 'meta':
        conversationId.value = data.conversation_id;
        break
      case 'token':
        item.content += data.text || '';
        scrollToBottom();
        break
      case 'tool_start':
        item.tools.push({
          callId: data.call_id,
          name: data.name,
          title: data.title,
          kind: data.kind,
          args: data.args || {},
          fields: data.fields || [],
          status: 'running',
          summary: '',
        });
        scrollToBottom();
        break
      case 'tool_result': {
        const tool = item.tools.find((t) => t.callId === data.call_id);
        if (tool) {
          tool.status = data.ok ? 'done' : 'failed';
          tool.summary = data.summary;
          tool.latencyMs = data.latency_ms;
        }
        if (data.ui && data.ui.type) item.uis.push(data.ui);
        scrollToBottom();
        break
      }
      case 'action_proposal': {
        item.action = {
          id: data.action_id,
          title: data.title,
          toolName: data.tool_name,
          args: data.args || {},
          fields: data.fields || [],
          context: data.context || null,
          risk: data.risk,
        };
        const tool = findTool(data.call_id);
        if (tool) {
          tool.status = 'waiting';
          tool.summary = '等待确认';
        }
        break
      }
      case 'action_result': {
        if (data.ui && data.ui.type) item.uis.push(data.ui);
        const tool = findTool(data.call_id);
        if (tool) {
          tool.status = data.ok ? 'done' : 'failed';
          tool.summary = data.ok ? '已执行' : '执行失败';
        }
        break
      }
      case 'capabilities':
        item.capabilities = data.groups || [];
        item.capabilityScope = data.scope;
        break
      case 'error':
        item.error = data.trace_id
          ? `${data.message || '出错了'}（trace ${data.trace_id}）`
          : data.message || '出错了';
        errorText.value = item.error;
        break
      case 'done':
        item.streaming = false;
        if (item.startedAt) {
          item.elapsed = (Date.now() - item.startedAt) / 1000;
        }
        break
    }
  }

  async function runStream(item, promise) {
    busy.value = true;
    errorText.value = '';
    try {
      await promise((event, data) => handleEvent(item, event, data));
    } catch (err) {
      item.error = err.message || String(err);
      errorText.value = item.error;
    } finally {
      item.streaming = false;
      busy.value = false;
      scrollToBottom();
    }
  }

  async function send(text, pageContext) {
    const content = (text || '').trim();
    if (!content || busy.value) return
    addMessage('user', content);
    const assistant = addMessage('assistant');
    await runStream(assistant, (onEvent) =>
      chat(
        cfg,
        {
          message: content,
          conversation_id: conversationId.value,
          page_context: pageContext || {},
        },
        onEvent,
      ),
    );
  }

  async function decide(action, approved) {
    if (!action || busy.value) return
    const assistant = addMessage('assistant');
    const key = approved ? 'confirmUrlTemplate' : 'rejectUrlTemplate';
    const url = resolveActionUrl(cfg, key, action.id);
    await runStream(assistant, (onEvent) => act(cfg, url, onEvent));
  }

  async function askCapabilities(scope = 'assistant') {
    if (busy.value) return
    await send(scope === 'platform' ? '这个后台有哪些功能？' : '你能做什么？', {});
  }

  return {
    messages,
    busy,
    canSend,
    errorText,
    conversationId,
    scrollHost,
    send,
    decide,
    askCapabilities,
  }
}

const _hoisted_1$a = { class: "aia-shell" };
const _hoisted_2$a = { class: "aia-launcher__label" };
const _hoisted_3$a = {
  key: 1,
  class: "aia-panel",
  role: "dialog",
  "aria-label": "AI 助手"
};
const _hoisted_4$8 = { class: "aia-header" };
const _hoisted_5$6 = { class: "aia-header__title" };
const _hoisted_6$4 = { key: 0 };
const _hoisted_7$4 = {
  key: 0,
  class: "aia-empty"
};
const _hoisted_8$4 = { class: "aia-empty__title" };
const _hoisted_9$4 = { class: "aia-suggestions" };
const _hoisted_10$3 = ["onClick"];
const _hoisted_11$2 = {
  key: 0,
  class: "aia-banner"
};
const _hoisted_12$2 = ["disabled", "onKeydown"];
const _hoisted_13$2 = ["disabled"];
const _hoisted_14$1 = {
  key: 0,
  class: "aia-spinner"
};
const _hoisted_15$1 = { key: 1 };

const POS_KEY = 'aia.position';

var App$1 = {
  __name: 'App',
  props: {
  config: { type: Object, default: () => ({}) },
},
  setup(__props) {

const props = __props;

const cfg = {
  apiBase: '/api/ai',
  title: 'AI 助手',
  bootstrapUrl: '/api/ai/bootstrap/',
  chatUrl: '/api/ai/chat/',
  capabilitiesUrl: '/api/ai/capabilities/',
  confirmUrlTemplate: '/api/ai/actions/{id}/confirm/',
  rejectUrlTemplate: '/api/ai/actions/{id}/reject/',
  pageContext: {},
  ...props.config,
};

// 浮窗位置：可拖拽，记在 localStorage
const pos = tk(
  (() => {
    try {
      const saved = JSON.parse(localStorage.getItem(POS_KEY) || 'null');
      if (saved && typeof saved.right === 'number') return saved
    } catch (err) {
      /* 忽略损坏的缓存 */
    }
    return { right: 24, bottom: 24 }
  })(),
);

let dragState = null;
let dragged = false;

const isAppSurface = iK(() => cfg.surface === 'app');

const platformQuestion = iK(() =>
  isAppSurface.value ? '这个系统有哪些功能？' : '这个后台有哪些功能？',
);
const platformLabel = iK(() => (isAppSurface.value ? '系统有哪些功能' : '后台有哪些功能'));
const emptyTitle = iK(() => {
  if (cfg.emptyTitle) return cfg.emptyTitle
  return isAppSurface.value
    ? '可以帮你查数据，也能代你完成操作'
    : '可以帮你查数据，也能代你操作后台'
});

// 页面可以通过 cfg.suggestions 指定「这句页面该问什么」
const suggestions = iK(() => {
  const custom = Array.isArray(cfg.suggestions) ? cfg.suggestions : [];
  if (custom.length) {
    return custom.slice(0, 4).map((item) =>
      typeof item === 'string' ? { label: item, question: item } : item,
    )
  }
  return [
    { label: platformLabel.value, question: platformQuestion.value },
    { label: '你能做什么', question: '你能做什么？' },
  ]
});

const open = tk(false);
const draft = tk('');
const { messages, busy, errorText, scrollHost, send, decide } = useChat(cfg);

function startDrag(event) {
  if (event.button !== undefined && event.button !== 0) return
  dragState = {
    x: event.clientX,
    y: event.clientY,
    right: pos.value.right,
    bottom: pos.value.bottom,
    moved: 0,
  };
  dragged = false;
  window.addEventListener('pointermove', onDrag);
  window.addEventListener('pointerup', endDrag);
}

function onDrag(event) {
  if (!dragState) return
  const dx = event.clientX - dragState.x;
  const dy = event.clientY - dragState.y;
  dragState.moved = Math.max(dragState.moved, Math.abs(dx) + Math.abs(dy));
  if (dragState.moved > 4) dragged = true;
  pos.value = {
    right: Math.max(8, Math.min(window.innerWidth - 80, dragState.right - dx)),
    bottom: Math.max(8, Math.min(window.innerHeight - 80, dragState.bottom - dy)),
  };
}

function endDrag() {
  window.removeEventListener('pointermove', onDrag);
  window.removeEventListener('pointerup', endDrag);
  if (dragState) {
    localStorage.setItem(POS_KEY, JSON.stringify(pos.value));
  }
  dragState = null;
}

function toggle() {
  if (dragged) {
    dragged = false;
    return
  }
  open.value = !open.value;
  if (open.value) t3(() => textarea.value?.focus());
}

const textarea = tk(null);

function currentContext() {
  if (typeof cfg.getPageContext === 'function') return cfg.getPageContext()
  return cfg.pageContext || {}
}

function submit() {
  const text = draft.value.trim();
  if (!text || busy.value) return
  draft.value = '';
  send(text, currentContext());
}

function quickAsk(question) {
  if (busy.value) return
  send(question, currentContext());
}

function onDecide({ action, approved }) {
  decide(action, approved);
}

nS(
  () => messages.value.length,
  () => {
    t3(() => {
      if (scrollHost.value) scrollHost.value.scrollTop = scrollHost.value.scrollHeight;
    });
  },
);

return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$a, [
    (!open.value)
      ? (ie(), io("button", {
          key: 0,
          class: "aia-launcher",
          type: "button",
          title: "拖动可移动，点击打开",
          style: G({ right: pos.value.right + 'px', bottom: pos.value.bottom + 'px' }),
          onPointerdown: startDrag,
          onClick: toggle
        }, [
          _cache[1] || (_cache[1] = ih("span", { class: "aia-launcher__icon" }, "AI", -1 /* CACHED */)),
          ih("span", _hoisted_2$a, eu(cfg.title), 1 /* TEXT */)
        ], 36 /* STYLE, NEED_HYDRATION */))
      : (ie(), io("section", _hoisted_3$a, [
          ih("header", _hoisted_4$8, [
            ih("div", _hoisted_5$6, [
              _cache[2] || (_cache[2] = ih("span", { class: "aia-dot" }, null, -1 /* CACHED */)),
              i_(" " + eu(cfg.title) + " ", 1 /* TEXT */),
              (cfg.user?.username)
                ? (ie(), io("small", _hoisted_6$4, "· " + eu(cfg.user.username), 1 /* TEXT */))
                : ib("v-if", true)
            ]),
            ih("button", {
              class: "aia-icon-btn",
              type: "button",
              title: "关闭",
              onClick: toggle
            }, "×")
          ]),
          ih("div", {
            ref_key: "scrollHost",
            ref: scrollHost,
            class: "aia-body"
          }, [
            (!tO(messages).length)
              ? (ie(), io("div", _hoisted_7$4, [
                  ih("p", _hoisted_8$4, eu(emptyTitle.value), 1 /* TEXT */),
                  _cache[3] || (_cache[3] = ih("p", { class: "aia-empty__hint" }, "写操作会先弹确认卡片，你点确认后才会执行。", -1 /* CACHED */)),
                  ih("div", _hoisted_9$4, [
                    (ie(true), io(r8, null, lD(suggestions.value, (item, index) => {
                      return (ie(), io("button", {
                        key: index,
                        type: "button",
                        onClick: $event => (quickAsk(item.question))
                      }, eu(item.label), 9 /* TEXT, PROPS */, _hoisted_10$3))
                    }), 128 /* KEYED_FRAGMENT */))
                  ])
                ]))
              : ib("v-if", true),
            (ie(true), io(r8, null, lD(tO(messages), (item) => {
              return (ie(), is(MessageItem, {
                key: item.id,
                message: item,
                onDecide: onDecide
              }, null, 8 /* PROPS */, ["message"]))
            }), 128 /* KEYED_FRAGMENT */))
          ], 512 /* NEED_PATCH */),
          (tO(errorText))
            ? (ie(), io("div", _hoisted_11$2, eu(tO(errorText)), 1 /* TEXT */))
            : ib("v-if", true),
          ih("form", {
            class: "aia-composer",
            onSubmit: s_(submit, ["prevent"])
          }, [
            nf(ih("textarea", {
              ref_key: "textarea",
              ref: textarea,
              "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((draft).value = $event)),
              class: "aia-input",
              rows: "1",
              placeholder: "问点什么，或者让它帮你改数据…",
              disabled: tO(busy),
              onKeydown: sb(s_(submit, ["exact","prevent"]), ["enter"])
            }, null, 40 /* PROPS, NEED_HYDRATION */, _hoisted_12$2), [
              [si, draft.value]
            ]),
            ih("button", {
              class: "aia-send",
              type: "submit",
              disabled: tO(busy) || !draft.value.trim()
            }, [
              (tO(busy))
                ? (ie(), io("span", _hoisted_14$1))
                : (ie(), io("span", _hoisted_15$1, "发送"))
            ], 8 /* PROPS */, _hoisted_13$2)
          ], 32 /* NEED_HYDRATION */)
        ]))
  ]))
}
}

};

/**
 * 把助手挂到指定元素上。
 *
 * 后台由中间件注入 #ai-admin-root 后自动调用；业务端 SPA 自己 import 调用：
 *   mountAiAssistant(el, { surface: 'app', chatUrl: '/api/ai/chat/', getToken })
 */
function mountAiAssistant(element, config = {}) {
  if (!element) return null
  if (element.dataset.mounted) return null
  element.dataset.mounted = '1';
  return sT(App$1, { config }).mount(element)
}

// 自动挂载：只在"中间件注入"的场景发生，SPA 里 import 不会触发
const mountPoint =
  typeof document !== 'undefined' ? document.getElementById('ai-admin-root') : null;

if (mountPoint && window.__AI_ASSISTANT_CONFIG__) {
  mountAiAssistant(mountPoint, window.__AI_ASSISTANT_CONFIG__);
}

const ACCESS_KEY = 'spa_access';
const REFRESH_KEY = 'spa_refresh';
const USER_KEY = 'spa_user';

function getToken() {
  return localStorage.getItem(ACCESS_KEY) || ''
}

function getRefresh() {
  return localStorage.getItem(REFRESH_KEY) || ''
}

function getUser() {
  return localStorage.getItem(USER_KEY) || ''
}

function saveSession(username, data) {
  localStorage.setItem(ACCESS_KEY, data.access);
  if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh);
  localStorage.setItem(USER_KEY, username);
}

function clearSession() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

async function refreshToken() {
  const refresh = getRefresh();
  if (!refresh) return false
  const response = await fetch('/api/token/refresh/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
  });
  if (!response.ok) return false
  const data = await response.json();
  localStorage.setItem(ACCESS_KEY, data.access);
  return true
}

/** 给 AI 面板用：401 时换新 token。 */
async function refreshSession() {
  try {
    return await refreshToken()
  } catch {
    return false
  }
}

async function login(username, password) {
  const response = await fetch('/api/token/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || '用户名或密码不正确')
  }
  saveSession(username, data);
  return data
}

async function api(path, options = {}, retried = false) {
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`,
      'X-AI-Surface': 'app',
      ...(options.headers || {}),
    },
  });

  if (response.status === 401 && !retried) {
    const ok = await refreshToken();
    if (ok) return api(path, options, true)
    clearSession();
    throw new Error('登录已过期，请重新登录')
  }

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message =
      payload?.error?.message || payload?.detail || `请求失败（${response.status}）`;
    throw new Error(message)
  }
  return payload
}

const assetsApi = {
  me: () => api('/api/assets/me/'),
  zones: () => api('/api/assets/zones/'),
  subnets: () => api('/api/assets/subnets/'),
  createZone: (body) =>
    api('/api/assets/zones/', { method: 'POST', body: JSON.stringify(body) }),
  createSubnet: (body) =>
    api('/api/assets/subnets/', { method: 'POST', body: JSON.stringify(body) }),
  ips: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) query.set(key, value);
    });
    const suffix = query.toString() ? `?${query}` : '';
    return api(`/api/assets/ips/${suffix}`)
  },
  reserve: (subnetId, body) =>
    api(`/api/assets/subnets/${subnetId}/reserve/`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  importIps: (subnetId, csv) =>
    api(`/api/assets/subnets/${subnetId}/import/`, {
      method: 'POST',
      body: JSON.stringify({ csv }),
    }),
  history: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) query.set(key, value);
    });
    const suffix = query.toString() ? `?${query}` : '';
    return api(`/api/assets/history/${suffix}`)
  },
  allocate: (subnetId, body) =>
    api(`/api/assets/subnets/${subnetId}/allocate/`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  updateSubnet: (id, body) =>
    api(`/api/assets/subnets/${id}/`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteSubnet: (id) => api(`/api/assets/subnets/${id}/`, { method: 'DELETE', body: '{}' }),
  release: (ipId) =>
    api(`/api/assets/ips/${ipId}/release/`, { method: 'POST', body: '{}' }),
};

const _hoisted_1$9 = { class: "modal" };
const _hoisted_2$9 = ["value"];
const _hoisted_3$9 = {
  key: 0,
  class: "modal-hint"
};
const _hoisted_4$7 = { class: "modal-actions" };
const _hoisted_5$5 = ["disabled"];


var AllocateDialog = {
  __name: 'AllocateDialog',
  props: {
  subnets: { type: Array, default: () => [] },
  defaultSubnetId: { type: [Number, String], default: '' },
},
  emits: ['submit', 'close'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;

const subnetId = tk(props.defaultSubnetId || (props.subnets[0]?.id ?? ''));
const hostname = tk('');
const note = tk('');
const busy = tk(false);

nS(
  () => props.subnets,
  (rows) => {
    if (!subnetId.value && rows.length) subnetId.value = rows[0].id;
  },
);

const current = iK(() => props.subnets.find((s) => String(s.id) === String(subnetId.value)));

function submit() {
  if (busy.value || !subnetId.value) return
  busy.value = true;
  emit('submit', {
    subnetId: subnetId.value,
    hostname: hostname.value.trim(),
    note: note.value.trim(),
  });
  setTimeout(() => (busy.value = false), 400);
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: "modal-mask",
    onClick: _cache[4] || (_cache[4] = s_($event => (_ctx.$emit('close')), ["self"]))
  }, [
    ih("div", _hoisted_1$9, [
      _cache[8] || (_cache[8] = ih("h2", null, "分配 IP", -1 /* CACHED */)),
      _cache[9] || (_cache[9] = ih("p", { class: "modal-sub" }, "地址由服务端从子网中挑选，避免冲突。", -1 /* CACHED */)),
      ih("label", null, [
        _cache[5] || (_cache[5] = ih("span", null, "子网", -1 /* CACHED */)),
        nf(ih("select", {
          "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((subnetId).value = $event))
        }, [
          (ie(true), io(r8, null, lD(__props.subnets, (subnet) => {
            return (ie(), io("option", {
              key: subnet.id,
              value: subnet.id
            }, eu(subnet.zone) + " · " + eu(subnet.cidr) + " " + eu(subnet.purpose ? '（' + subnet.purpose + '）' : ''), 9 /* TEXT, PROPS */, _hoisted_2$9))
          }), 128 /* KEYED_FRAGMENT */))
        ], 512 /* NEED_PATCH */), [
          [su, subnetId.value]
        ])
      ]),
      (current.value)
        ? (ie(), io("p", _hoisted_3$9, " 已用 " + eu(current.value.used) + " / " + eu(current.value.total) + "，剩余 " + eu(current.value.total - current.value.used), 1 /* TEXT */))
        : ib("v-if", true),
      ih("label", null, [
        _cache[6] || (_cache[6] = ih("span", null, "主机名", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((hostname).value = $event)),
          placeholder: "例如 printer-01"
        }, null, 512 /* NEED_PATCH */), [
          [si, hostname.value]
        ])
      ]),
      ih("label", null, [
        _cache[7] || (_cache[7] = ih("span", null, "备注", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((note).value = $event)),
          placeholder: "可选"
        }, null, 512 /* NEED_PATCH */), [
          [si, note.value]
        ])
      ]),
      ih("div", _hoisted_4$7, [
        ih("button", {
          type: "button",
          class: "btn ghost",
          onClick: _cache[3] || (_cache[3] = $event => (_ctx.$emit('close')))
        }, "取消"),
        ih("button", {
          type: "button",
          class: "btn primary",
          disabled: busy.value,
          onClick: submit
        }, eu(busy.value ? '分配中…' : '确认分配'), 9 /* TEXT, PROPS */, _hoisted_5$5)
      ])
    ])
  ]))
}
}

};

const _hoisted_1$8 = { class: "modal modal-wide" };
const _hoisted_2$8 = { class: "modal-sub" };
const _hoisted_3$8 = { class: "mono" };
const _hoisted_4$6 = { class: "timeline" };
const _hoisted_5$4 = { class: "timeline__body" };
const _hoisted_6$3 = { class: "timeline__head" };
const _hoisted_7$3 = { class: "muted" };
const _hoisted_8$3 = { class: "timeline__meta" };
const _hoisted_9$3 = {
  key: 0,
  class: "empty"
};
const _hoisted_10$2 = { class: "modal-actions" };


var HistoryDialog = {
  __name: 'HistoryDialog',
  props: {
  address: { type: String, default: '' },
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
},
  emits: ['close'],
  setup(__props) {




const TONES = {
  allocate: 'ok',
  release: 'muted',
  reserve: 'warn',
  update: 'info',
};

function tone(row) {
  return TONES[row.action_code] || 'muted'
}

function when(value) {
  return value ? value.slice(0, 16).replace('T', ' ') : '—'
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: "modal-mask",
    onClick: _cache[1] || (_cache[1] = s_($event => (_ctx.$emit('close')), ["self"]))
  }, [
    ih("div", _hoisted_1$8, [
      _cache[3] || (_cache[3] = ih("h2", null, "变更记录", -1 /* CACHED */)),
      ih("p", _hoisted_2$8, [
        ih("span", _hoisted_3$8, eu(__props.address), 1 /* TEXT */),
        _cache[2] || (_cache[2] = i_(" 的分配 / 回收 / 保留轨迹", -1 /* CACHED */))
      ]),
      ih("div", _hoisted_4$6, [
        (ie(true), io(r8, null, lD(__props.rows, (row) => {
          return (ie(), io("div", {
            key: row.id,
            class: "timeline__item"
          }, [
            ih("span", {
              class: Y(['badge', tone(row)])
            }, eu(row.action), 3 /* TEXT, CLASS */),
            ih("div", _hoisted_5$4, [
              ih("div", _hoisted_6$3, [
                ih("strong", null, eu(row.hostname || '未命名'), 1 /* TEXT */),
                ih("span", _hoisted_7$3, eu(when(row.created_at)), 1 /* TEXT */)
              ]),
              ih("p", _hoisted_8$3, [
                i_(" 操作人：" + eu(row.user) + " ", 1 /* TEXT */),
                (row.note)
                  ? (ie(), io(r8, { key: 0 }, [
                      i_(" · " + eu(row.note), 1 /* TEXT */)
                    ], 64 /* STABLE_FRAGMENT */))
                  : ib("v-if", true),
                (row.subnet)
                  ? (ie(), io(r8, { key: 1 }, [
                      i_(" · " + eu(row.subnet), 1 /* TEXT */)
                    ], 64 /* STABLE_FRAGMENT */))
                  : ib("v-if", true)
              ])
            ])
          ]))
        }), 128 /* KEYED_FRAGMENT */)),
        (!__props.rows.length)
          ? (ie(), io("p", _hoisted_9$3, eu(__props.loading ? '加载中…' : '这个地址还没有变更记录'), 1 /* TEXT */))
          : ib("v-if", true)
      ]),
      ih("div", _hoisted_10$2, [
        ih("button", {
          type: "button",
          class: "btn ghost",
          onClick: _cache[0] || (_cache[0] = $event => (_ctx.$emit('close')))
        }, "关闭")
      ])
    ])
  ]))
}
}

};

const _hoisted_1$7 = { class: "modal modal-wide" };
const _hoisted_2$7 = ["value"];
const _hoisted_3$7 = {
  key: 0,
  class: "muted"
};
const _hoisted_4$5 = { class: "modal-actions" };
const _hoisted_5$3 = ["disabled"];


var ImportDialog = {
  __name: 'ImportDialog',
  props: {
  subnets: { type: Array, default: () => [] },
  defaultSubnetId: { type: [Number, String], default: '' },
},
  emits: ['submit', 'close'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;

const subnetId = tk(props.defaultSubnetId || (props.subnets[0]?.id ?? ''));
const csv = tk('');
const fileName = tk('');

const canSubmit = iK(() => Boolean(subnetId.value) && Boolean(csv.value.trim()));

function pickFile(event) {
  const file = event.target.files?.[0];
  if (!file) return
  fileName.value = file.name;
  const reader = new FileReader();
  reader.onload = () => {
    csv.value = String(reader.result || '');
  };
  reader.readAsText(file, 'utf-8');
}

function submit() {
  if (!canSubmit.value) return
  emit('submit', { subnetId: subnetId.value, csv: csv.value });
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: "modal-mask",
    onClick: _cache[3] || (_cache[3] = s_($event => (_ctx.$emit('close')), ["self"]))
  }, [
    ih("div", _hoisted_1$7, [
      _cache[7] || (_cache[7] = ih("h2", null, "批量导入 IP", -1 /* CACHED */)),
      _cache[8] || (_cache[8] = ih("p", { class: "modal-sub" }, [
        i_(" 每行 "),
        ih("code", null, "地址,主机名,备注"),
        i_("；空行和 # 开头的行会跳过，表头可有可无。 ")
      ], -1 /* CACHED */)),
      ih("label", null, [
        _cache[4] || (_cache[4] = ih("span", null, "子网", -1 /* CACHED */)),
        nf(ih("select", {
          "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((subnetId).value = $event))
        }, [
          (ie(true), io(r8, null, lD(__props.subnets, (subnet) => {
            return (ie(), io("option", {
              key: subnet.id,
              value: subnet.id
            }, eu(subnet.zone) + " · " + eu(subnet.cidr), 9 /* TEXT, PROPS */, _hoisted_2$7))
          }), 128 /* KEYED_FRAGMENT */))
        ], 512 /* NEED_PATCH */), [
          [su, subnetId.value]
        ])
      ]),
      ih("label", null, [
        _cache[5] || (_cache[5] = ih("span", null, "CSV 文件", -1 /* CACHED */)),
        ih("input", {
          type: "file",
          accept: ".csv,.txt",
          onChange: pickFile
        }, null, 32 /* NEED_HYDRATION */),
        (fileName.value)
          ? (ie(), io("small", _hoisted_3$7, "已读取 " + eu(fileName.value), 1 /* TEXT */))
          : ib("v-if", true)
      ]),
      ih("label", null, [
        _cache[6] || (_cache[6] = ih("span", null, "或直接粘贴", -1 /* CACHED */)),
        nf(ih("textarea", {
          "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((csv).value = $event)),
          rows: "6",
          placeholder: "10.20.1.10,app-10,业务应用\n10.20.1.11,app-11"
        }, null, 512 /* NEED_PATCH */), [
          [si, csv.value]
        ])
      ]),
      ih("div", _hoisted_4$5, [
        ih("button", {
          type: "button",
          class: "btn ghost",
          onClick: _cache[2] || (_cache[2] = $event => (_ctx.$emit('close')))
        }, "取消"),
        ih("button", {
          type: "button",
          class: "btn primary",
          disabled: !canSubmit.value,
          onClick: submit
        }, " 开始导入 ", 8 /* PROPS */, _hoisted_5$3)
      ])
    ])
  ]))
}
}

};

const _hoisted_1$6 = { class: "table-wrap" };
const _hoisted_2$6 = { class: "data-table" };
const _hoisted_3$6 = { class: "mono" };
const _hoisted_4$4 = { class: "mono" };
const _hoisted_5$2 = { class: "muted" };
const _hoisted_6$2 = ["onClick"];
const _hoisted_7$2 = ["onClick"];
const _hoisted_8$2 = { key: 0 };
const _hoisted_9$2 = {
  colspan: "7",
  class: "empty"
};


var IpTable = {
  __name: 'IpTable',
  props: {
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  canRelease: { type: Boolean, default: false },
},
  emits: ['release', 'history'],
  setup(__props) {




const COLORS = {
  allocated: 'ok',
  reserved: 'warn',
  conflict: 'danger',
  available: 'muted',
};

function tone(row) {
  return COLORS[row.status_code] || 'muted'
}

return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$6, [
    ih("table", _hoisted_2$6, [
      _cache[0] || (_cache[0] = ih("thead", null, [
        ih("tr", null, [
          ih("th", null, "IP 地址"),
          ih("th", null, "子网"),
          ih("th", null, "区域"),
          ih("th", null, "状态"),
          ih("th", null, "主机名"),
          ih("th", null, "分配时间"),
          ih("th", null, "操作")
        ])
      ], -1 /* CACHED */)),
      ih("tbody", null, [
        (ie(true), io(r8, null, lD(__props.rows, (row) => {
          return (ie(), io("tr", {
            key: row.id
          }, [
            ih("td", _hoisted_3$6, eu(row.address), 1 /* TEXT */),
            ih("td", _hoisted_4$4, eu(row.subnet), 1 /* TEXT */),
            ih("td", null, eu(row.zone), 1 /* TEXT */),
            ih("td", null, [
              ih("span", {
                class: Y(['badge', tone(row)])
              }, eu(row.status), 3 /* TEXT, CLASS */)
            ]),
            ih("td", null, eu(row.hostname || '—'), 1 /* TEXT */),
            ih("td", _hoisted_5$2, eu(row.allocated_at ? row.allocated_at.slice(0, 16).replace('T', ' ') : '—'), 1 /* TEXT */),
            ih("td", null, [
              ih("button", {
                class: "link-btn",
                type: "button",
                onClick: $event => (_ctx.$emit('history', row))
              }, "历史", 8 /* PROPS */, _hoisted_6$2),
              (__props.canRelease)
                ? (ie(), io("button", {
                    key: 0,
                    class: "link-btn danger",
                    type: "button",
                    onClick: $event => (_ctx.$emit('release', row))
                  }, " 回收 ", 8 /* PROPS */, _hoisted_7$2))
                : ib("v-if", true)
            ])
          ]))
        }), 128 /* KEYED_FRAGMENT */)),
        (!__props.rows.length)
          ? (ie(), io("tr", _hoisted_8$2, [
              ih("td", _hoisted_9$2, eu(__props.loading ? '加载中…' : '没有匹配的 IP'), 1 /* TEXT */)
            ]))
          : ib("v-if", true)
      ])
    ])
  ]))
}
}

};

const _hoisted_1$5 = { class: "login-wrap" };
const _hoisted_2$5 = {
  key: 0,
  class: "login-error"
};
const _hoisted_3$5 = ["disabled"];


var LoginPanel = {
  __name: 'LoginPanel',
  emits: ['submit'],
  setup(__props, { expose: __expose, emit: __emit }) {

const emit = __emit;
const username = tk('');
const password = tk('');
const error = tk('');
const busy = tk(false);

async function submit() {
  if (busy.value) return
  error.value = '';
  busy.value = true;
  try {
    emit('submit', { username: username.value.trim(), password: password.value });
  } finally {
    busy.value = false;
  }
}

function showError(message) {
  error.value = message;
}

__expose({ showError });

return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$5, [
    ih("form", {
      class: "login-card",
      onSubmit: s_(submit, ["prevent"])
    }, [
      _cache[4] || (_cache[4] = ih("h1", null, "网络资产管理", -1 /* CACHED */)),
      _cache[5] || (_cache[5] = ih("p", { class: "login-sub" }, "IP 分配 · 子网规划 · 区域管理", -1 /* CACHED */)),
      ih("label", null, [
        _cache[2] || (_cache[2] = ih("span", null, "用户名", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((username).value = $event)),
          autocomplete: "username",
          required: ""
        }, null, 512 /* NEED_PATCH */), [
          [si, username.value]
        ])
      ]),
      ih("label", null, [
        _cache[3] || (_cache[3] = ih("span", null, "密码", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((password).value = $event)),
          type: "password",
          autocomplete: "current-password",
          required: ""
        }, null, 512 /* NEED_PATCH */), [
          [si, password.value]
        ])
      ]),
      (error.value)
        ? (ie(), io("p", _hoisted_2$5, eu(error.value), 1 /* TEXT */))
        : ib("v-if", true),
      ih("button", {
        type: "submit",
        disabled: busy.value
      }, eu(busy.value ? '登录中…' : '登录'), 9 /* TEXT, PROPS */, _hoisted_3$5)
    ], 32 /* NEED_HYDRATION */)
  ]))
}
}

};

const _hoisted_1$4 = { class: "modal" };
const _hoisted_2$4 = ["value"];
const _hoisted_3$4 = { class: "modal-actions" };
const _hoisted_4$3 = ["disabled"];


var ReserveDialog = {
  __name: 'ReserveDialog',
  props: {
  subnets: { type: Array, default: () => [] },
  defaultSubnetId: { type: [Number, String], default: '' },
},
  emits: ['submit', 'close'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;

const subnetId = tk(props.defaultSubnetId || (props.subnets[0]?.id ?? ''));
const address = tk('');
const hostname = tk('');
const note = tk('');

const canSubmit = iK(() => Boolean(subnetId.value) && Boolean(address.value.trim()));

function submit() {
  if (!canSubmit.value) return
  emit('submit', {
    subnetId: subnetId.value,
    address: address.value.trim(),
    hostname: hostname.value.trim(),
    note: note.value.trim(),
  });
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: "modal-mask",
    onClick: _cache[5] || (_cache[5] = s_($event => (_ctx.$emit('close')), ["self"]))
  }, [
    ih("div", _hoisted_1$4, [
      _cache[10] || (_cache[10] = ih("h2", null, "保留 IP", -1 /* CACHED */)),
      _cache[11] || (_cache[11] = ih("p", { class: "modal-sub" }, "用于 VIP、网关、打印机等固定地址，不会被自动分配。", -1 /* CACHED */)),
      ih("label", null, [
        _cache[6] || (_cache[6] = ih("span", null, "子网", -1 /* CACHED */)),
        nf(ih("select", {
          "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((subnetId).value = $event))
        }, [
          (ie(true), io(r8, null, lD(__props.subnets, (subnet) => {
            return (ie(), io("option", {
              key: subnet.id,
              value: subnet.id
            }, eu(subnet.zone) + " · " + eu(subnet.cidr), 9 /* TEXT, PROPS */, _hoisted_2$4))
          }), 128 /* KEYED_FRAGMENT */))
        ], 512 /* NEED_PATCH */), [
          [su, subnetId.value]
        ])
      ]),
      ih("label", null, [
        _cache[7] || (_cache[7] = ih("span", null, "IP 地址", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((address).value = $event)),
          placeholder: "10.20.1.100"
        }, null, 512 /* NEED_PATCH */), [
          [si, address.value]
        ])
      ]),
      ih("label", null, [
        _cache[8] || (_cache[8] = ih("span", null, "主机名 / 用途", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((hostname).value = $event)),
          placeholder: "核心网关"
        }, null, 512 /* NEED_PATCH */), [
          [si, hostname.value]
        ])
      ]),
      ih("label", null, [
        _cache[9] || (_cache[9] = ih("span", null, "备注", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((note).value = $event)),
          placeholder: "可选"
        }, null, 512 /* NEED_PATCH */), [
          [si, note.value]
        ])
      ]),
      ih("div", _hoisted_3$4, [
        ih("button", {
          type: "button",
          class: "btn ghost",
          onClick: _cache[4] || (_cache[4] = $event => (_ctx.$emit('close')))
        }, "取消"),
        ih("button", {
          type: "button",
          class: "btn primary",
          disabled: !canSubmit.value,
          onClick: submit
        }, " 确认保留 ", 8 /* PROPS */, _hoisted_4$3)
      ])
    ])
  ]))
}
}

};

const _hoisted_1$3 = { class: "modal" };
const _hoisted_2$3 = ["value"];
const _hoisted_3$3 = { class: "modal-actions" };
const _hoisted_4$2 = ["disabled"];


var SubnetDialog = {
  __name: 'SubnetDialog',
  props: {
  zones: { type: Array, default: () => [] },
  subnet: { type: Object, default: null },
},
  emits: ['submit', 'close'],
  setup(__props, { emit: __emit }) {

const props = __props;
const emit = __emit;

const editing = iK(() => Boolean(props.subnet));

const zoneId = tk(props.subnet?.zone_id ?? props.zones[0]?.id ?? '');
const cidr = tk(props.subnet?.cidr ?? '');
const gateway = tk(props.subnet?.gateway ?? '');
const vlan = tk(props.subnet?.vlan ?? '');
const purpose = tk(props.subnet?.purpose ?? '');

const canSubmit = iK(() => Boolean(zoneId.value) && Boolean(cidr.value.trim()));

function submit() {
  if (!canSubmit.value) return
  const body = {
    zone_id: zoneId.value,
    cidr: cidr.value.trim(),
    gateway: gateway.value.trim(),
    vlan_id: vlan.value,
    purpose: purpose.value.trim(),
  };
  if (props.subnet) body.id = props.subnet.id;
  emit('submit', body);
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: "modal-mask",
    onClick: _cache[6] || (_cache[6] = s_($event => (_ctx.$emit('close')), ["self"]))
  }, [
    ih("div", _hoisted_1$3, [
      ih("h2", null, eu(editing.value ? '编辑子网' : '新建子网'), 1 /* TEXT */),
      _cache[12] || (_cache[12] = ih("p", { class: "modal-sub" }, "网段必须落在所选区域，且不能与同区域已有网段重叠。", -1 /* CACHED */)),
      ih("label", null, [
        _cache[7] || (_cache[7] = ih("span", null, "网络区域", -1 /* CACHED */)),
        nf(ih("select", {
          "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((zoneId).value = $event))
        }, [
          (ie(true), io(r8, null, lD(__props.zones, (zone) => {
            return (ie(), io("option", {
              key: zone.id,
              value: zone.id
            }, eu(zone.zone), 9 /* TEXT, PROPS */, _hoisted_2$3))
          }), 128 /* KEYED_FRAGMENT */))
        ], 512 /* NEED_PATCH */), [
          [su, zoneId.value]
        ])
      ]),
      ih("label", null, [
        _cache[8] || (_cache[8] = ih("span", null, "网段（CIDR）", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((cidr).value = $event)),
          placeholder: "10.20.3.0/24"
        }, null, 512 /* NEED_PATCH */), [
          [si, cidr.value]
        ])
      ]),
      ih("label", null, [
        _cache[9] || (_cache[9] = ih("span", null, "网关", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((gateway).value = $event)),
          placeholder: "10.20.3.254（可选）"
        }, null, 512 /* NEED_PATCH */), [
          [si, gateway.value]
        ])
      ]),
      ih("label", null, [
        _cache[10] || (_cache[10] = ih("span", null, "VLAN", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((vlan).value = $event)),
          placeholder: "可选"
        }, null, 512 /* NEED_PATCH */), [
          [si, vlan.value]
        ])
      ]),
      ih("label", null, [
        _cache[11] || (_cache[11] = ih("span", null, "用途", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((purpose).value = $event)),
          placeholder: "办公网 / 服务器区"
        }, null, 512 /* NEED_PATCH */), [
          [si, purpose.value]
        ])
      ]),
      ih("div", _hoisted_3$3, [
        ih("button", {
          type: "button",
          class: "btn ghost",
          onClick: _cache[5] || (_cache[5] = $event => (_ctx.$emit('close')))
        }, "取消"),
        ih("button", {
          type: "button",
          class: "btn primary",
          disabled: !canSubmit.value,
          onClick: submit
        }, eu(editing.value ? '保存' : '创建'), 9 /* TEXT, PROPS */, _hoisted_4$2)
      ])
    ])
  ]))
}
}

};

const _hoisted_1$2 = { class: "table-wrap" };
const _hoisted_2$2 = { class: "data-table" };
const _hoisted_3$2 = { key: 0 };
const _hoisted_4$1 = { class: "mono" };
const _hoisted_5$1 = { class: "mono" };
const _hoisted_6$1 = { class: "usage" };
const _hoisted_7$1 = { class: "usage-bar" };
const _hoisted_8$1 = { class: "usage-text" };
const _hoisted_9$1 = { key: 0 };
const _hoisted_10$1 = ["onClick"];
const _hoisted_11$1 = ["onClick"];
const _hoisted_12$1 = { key: 0 };
const _hoisted_13$1 = ["colspan"];


var SubnetTable = {
  __name: 'SubnetTable',
  props: {
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  canManage: { type: Boolean, default: false },
},
  emits: ['edit', 'delete'],
  setup(__props) {




function barColor(percent) {
  if (percent >= 90) return '#dc2626'
  if (percent >= 70) return '#d97706'
  return '#2563eb'
}

return (_ctx, _cache) => {
  return (ie(), io("div", _hoisted_1$2, [
    ih("table", _hoisted_2$2, [
      ih("thead", null, [
        ih("tr", null, [
          _cache[0] || (_cache[0] = ih("th", null, "网段", -1 /* CACHED */)),
          _cache[1] || (_cache[1] = ih("th", null, "区域", -1 /* CACHED */)),
          _cache[2] || (_cache[2] = ih("th", null, "VLAN", -1 /* CACHED */)),
          _cache[3] || (_cache[3] = ih("th", null, "网关", -1 /* CACHED */)),
          _cache[4] || (_cache[4] = ih("th", null, "用途", -1 /* CACHED */)),
          _cache[5] || (_cache[5] = ih("th", null, "使用率", -1 /* CACHED */)),
          (__props.canManage)
            ? (ie(), io("th", _hoisted_3$2, "操作"))
            : ib("v-if", true)
        ])
      ]),
      ih("tbody", null, [
        (ie(true), io(r8, null, lD(__props.rows, (row) => {
          return (ie(), io("tr", {
            key: row.id
          }, [
            ih("td", _hoisted_4$1, eu(row.cidr), 1 /* TEXT */),
            ih("td", null, eu(row.zone), 1 /* TEXT */),
            ih("td", null, eu(row.vlan || '—'), 1 /* TEXT */),
            ih("td", _hoisted_5$1, eu(row.gateway || '—'), 1 /* TEXT */),
            ih("td", null, eu(row.purpose || '—'), 1 /* TEXT */),
            ih("td", null, [
              ih("div", _hoisted_6$1, [
                ih("div", _hoisted_7$1, [
                  ih("div", {
                    class: "usage-fill",
                    style: G({ width: row.percent + '%', background: barColor(row.percent) })
                  }, null, 4 /* STYLE */)
                ]),
                ih("span", _hoisted_8$1, eu(row.used) + " / " + eu(row.total) + "（" + eu(row.percent) + "%）", 1 /* TEXT */)
              ])
            ]),
            (__props.canManage)
              ? (ie(), io("td", _hoisted_9$1, [
                  ih("button", {
                    class: "link-btn",
                    type: "button",
                    onClick: $event => (_ctx.$emit('edit', row))
                  }, "编辑", 8 /* PROPS */, _hoisted_10$1),
                  ih("button", {
                    class: "link-btn danger",
                    type: "button",
                    onClick: $event => (_ctx.$emit('delete', row))
                  }, "删除", 8 /* PROPS */, _hoisted_11$1)
                ]))
              : ib("v-if", true)
          ]))
        }), 128 /* KEYED_FRAGMENT */)),
        (!__props.rows.length)
          ? (ie(), io("tr", _hoisted_12$1, [
              ih("td", {
                colspan: __props.canManage ? 7 : 6,
                class: "empty"
              }, eu(__props.loading ? '加载中…' : '还没有子网'), 9 /* TEXT, PROPS */, _hoisted_13$1)
            ]))
          : ib("v-if", true)
      ])
    ])
  ]))
}
}

};

const _hoisted_1$1 = { class: "modal" };
const _hoisted_2$1 = { class: "modal-actions" };
const _hoisted_3$1 = ["disabled"];


var ZoneDialog = {
  __name: 'ZoneDialog',
  emits: ['submit', 'close'],
  setup(__props, { emit: __emit }) {

const emit = __emit;

const name = tk('');
const code = tk('');
const kind = tk('physical');
const description = tk('');

const canSubmit = iK(() => Boolean(name.value.trim()) && Boolean(code.value.trim()));

function submit() {
  if (!canSubmit.value) return
  emit('submit', {
    name: name.value.trim(),
    code: code.value.trim(),
    kind: kind.value,
    description: description.value.trim(),
  });
}

return (_ctx, _cache) => {
  return (ie(), io("div", {
    class: "modal-mask",
    onClick: _cache[5] || (_cache[5] = s_($event => (_ctx.$emit('close')), ["self"]))
  }, [
    ih("div", _hoisted_1$1, [
      _cache[11] || (_cache[11] = ih("h2", null, "新建网络区域", -1 /* CACHED */)),
      _cache[12] || (_cache[12] = ih("p", { class: "modal-sub" }, "例如「南方中心」「北方中心」，代表一个隔离域。", -1 /* CACHED */)),
      ih("label", null, [
        _cache[6] || (_cache[6] = ih("span", null, "区域名称", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((name).value = $event)),
          placeholder: "南方中心"
        }, null, 512 /* NEED_PATCH */), [
          [si, name.value]
        ])
      ]),
      ih("label", null, [
        _cache[7] || (_cache[7] = ih("span", null, "区域编码", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((code).value = $event)),
          placeholder: "south（英文或拼音）"
        }, null, 512 /* NEED_PATCH */), [
          [si, code.value]
        ])
      ]),
      ih("label", null, [
        _cache[9] || (_cache[9] = ih("span", null, "类型", -1 /* CACHED */)),
        nf(ih("select", {
          "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((kind).value = $event))
        }, [...(_cache[8] || (_cache[8] = [
          ih("option", { value: "physical" }, "物理隔离域", -1 /* CACHED */),
          ih("option", { value: "logical" }, "逻辑隔离域", -1 /* CACHED */)
        ]))], 512 /* NEED_PATCH */), [
          [su, kind.value]
        ])
      ]),
      ih("label", null, [
        _cache[10] || (_cache[10] = ih("span", null, "说明", -1 /* CACHED */)),
        nf(ih("input", {
          "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((description).value = $event)),
          placeholder: "可选"
        }, null, 512 /* NEED_PATCH */), [
          [si, description.value]
        ])
      ]),
      ih("div", _hoisted_2$1, [
        ih("button", {
          type: "button",
          class: "btn ghost",
          onClick: _cache[4] || (_cache[4] = $event => (_ctx.$emit('close')))
        }, "取消"),
        ih("button", {
          type: "button",
          class: "btn primary",
          disabled: !canSubmit.value,
          onClick: submit
        }, " 创建 ", 8 /* PROPS */, _hoisted_3$1)
      ])
    ])
  ]))
}
}

};

const _hoisted_1 = {
  key: 0,
  class: "app-shell"
};
const _hoisted_2 = {
  key: 1,
  class: "app-shell"
};
const _hoisted_3 = { class: "topbar" };
const _hoisted_4 = { class: "topbar-right" };
const _hoisted_5 = { class: "who" };
const _hoisted_6 = { class: "toolbar" };
const _hoisted_7 = { class: "tabs" };
const _hoisted_8 = { class: "filters" };
const _hoisted_9 = ["value"];
const _hoisted_10 = ["value"];
const _hoisted_11 = {
  key: 0,
  class: "banner error"
};
const _hoisted_12 = {
  key: 1,
  class: "banner ok"
};
const _hoisted_13 = { class: "content" };
const _hoisted_14 = {
  key: 2,
  class: "pager"
};
const _hoisted_15 = { class: "muted" };
const _hoisted_16 = { class: "pager-actions" };
const _hoisted_17 = ["disabled"];
const _hoisted_18 = { class: "pager-text" };
const _hoisted_19 = ["disabled"];

const pageSize = 20;


var App = {
  __name: 'App',
  setup(__props) {

const authed = tk(Boolean(getToken()));
const user = tk(getUser());
const tab = tk('ip');

const zones = tk([]);
const subnets = tk([]);
const ips = tk([]);
const zoneId = tk('');
const subnetId = tk('');
const keyword = tk('');

const caps = tk({
  can_allocate: false,
  can_manage_zone: false,
  can_manage_subnet: false,
});

const loading = tk(false);
const error = tk('');
const toast = tk('');
const showAllocate = tk(false);
const showReserve = tk(false);
const showImport = tk(false);
const showZone = tk(false);
const showHistory = tk(false);
const historyAddress = tk('');
const historyRows = tk([]);
const historyLoading = tk(false);
const showSubnet = tk(false);
const editingSubnet = tk(null);

const page = tk(1);
const pages = tk(1);
const total = tk(0);
const loginPanel = tk(null);
const aiHost = tk(null);
let aiMounted = false;

// ---------------------------------------------------------------------------
function flash(message) {
  toast.value = message;
  setTimeout(() => {
    if (toast.value === message) toast.value = '';
  }, 3200);
}

async function guard(task) {
  error.value = '';
  loading.value = true;
  try {
    await task();
  } catch (err) {
    error.value = err.message || String(err);
    if (String(err.message).includes('登录已过期')) {
      authed.value = false;
    }
  } finally {
    loading.value = false;
  }
}

async function loadZones() {
  const payload = await assetsApi.zones();
  zones.value = payload.data.rows;
}

async function loadSubnets() {
  const payload = await assetsApi.subnets();
  subnets.value = payload.data.rows;
}

async function loadIps() {
  const payload = await assetsApi.ips({
    zone: zoneId.value,
    subnet: subnetId.value,
    q: keyword.value,
    page: page.value,
    page_size: pageSize,
  });
  ips.value = payload.data.rows;
  total.value = payload.data.count;
  pages.value = payload.data.pages;
}

async function openHistory(row) {
  historyAddress.value = row.address;
  historyRows.value = [];
  showHistory.value = true;
  historyLoading.value = true;
  try {
    const payload = await assetsApi.history({ address: row.address, limit: 50 });
    historyRows.value = payload.data.rows;
  } catch (err) {
    error.value = err.message || String(err);
  } finally {
    historyLoading.value = false;
  }
}

async function loadMe() {
  const payload = await assetsApi.me();
  caps.value = payload.data;
  if (payload.data.username) user.value = payload.data.username;
}

async function loadAll() {
  await guard(async () => {
    await Promise.all([loadMe(), loadZones(), loadSubnets()]);
    await loadIps();
  });
}

// ---------------------------------------------------------------------------
async function onLogin({ username, password }) {
  try {
    await login(username, password);
    user.value = username;
    authed.value = true;
    await loadAll();
  } catch (err) {
    loginPanel.value?.showError(err.message);
  }
}

function logout() {
  clearSession();
  authed.value = false;
  zoneId.value = '';
  subnetId.value = '';
  keyword.value = '';
  zones.value = [];
  subnets.value = [];
  ips.value = [];
  caps.value = { can_allocate: false, can_manage_zone: false, can_manage_subnet: false };
}

async function createZone(form) {
  await guard(async () => {
    const payload = await assetsApi.createZone(form);
    showZone.value = false;
    flash(`已创建区域 ${payload.data.zone}`);
    await Promise.all([loadZones(), loadSubnets()]);
  });
}

async function createSubnet(form) {
  await guard(async () => {
    const payload = form.id
      ? await assetsApi.updateSubnet(form.id, form)
      : await assetsApi.createSubnet(form);
    showSubnet.value = false;
    editingSubnet.value = null;
    flash(payload.message || `已保存 ${payload.data.cidr}`);
    await Promise.all([loadZones(), loadSubnets(), loadIps()]);
  });
}

function openCreateSubnet() {
  editingSubnet.value = null;
  showSubnet.value = true;
}

function openEditSubnet(subnet) {
  editingSubnet.value = subnet;
  showSubnet.value = true;
}

function closeSubnetDialog() {
  showSubnet.value = false;
  editingSubnet.value = null;
}

async function removeSubnet(subnet) {
  if (!window.confirm(`确定删除子网 ${subnet.cidr}？`)) return
  await guard(async () => {
    await assetsApi.deleteSubnet(subnet.id);
    flash(`已删除子网 ${subnet.cidr}`);
    await Promise.all([loadZones(), loadSubnets(), loadIps()]);
  });
}

async function gotoPage(target) {
  if (target < 1 || target > pages.value || target === page.value) return
  page.value = target;
  await guard(loadIps);
}

function openAllocate() {
  showAllocate.value = true;
}

async function submitReserve({ subnetId: target, address, hostname, note }) {
  await guard(async () => {
    const payload = await assetsApi.reserve(target, { address, hostname, note });
    showReserve.value = false;
    flash(payload.message || `已保留 ${payload.data.ip}`);
    await Promise.all([loadSubnets(), loadIps()]);
  });
}

async function submitImport({ subnetId: target, csv }) {
  await guard(async () => {
    const payload = await assetsApi.importIps(target, csv);
    showImport.value = false;
    const data = payload.data;
    flash(`导入 ${data.imported} 条${data.skipped.length ? `，跳过 ${data.skipped.length} 条` : ''}`);
    await Promise.all([loadSubnets(), loadIps()]);
  });
}

function contextSummary() {
  const zoneName = zones.value.find((z) => String(z.id) === String(zoneId.value))?.zone;
  const subnetCidr = subnets.value.find((s) => String(s.id) === String(subnetId.value))?.cidr;
  const parts = [];
  if (tab.value === 'ip') parts.push('正在看 IP 资产列表');
  if (tab.value === 'subnet') parts.push('正在看子网列表');
  if (tab.value === 'history') parts.push('正在看变更记录');
  if (zoneName) parts.push(`区域：${zoneName}`);
  if (subnetCidr) parts.push(`子网：${subnetCidr}`);
  if (keyword.value) parts.push(`关键词：${keyword.value}`);
  return parts.join('；')
}

async function submitAllocate({ subnetId: target, hostname, note }) {
  await guard(async () => {
    const payload = await assetsApi.allocate(target, { hostname, note });
    showAllocate.value = false;
    flash(`已分配 ${payload.data.ip} 给 ${payload.data.hostname || '未命名主机'}`);
    await Promise.all([loadSubnets(), loadIps()]);
  });
}

async function release(row) {
  if (!window.confirm(`确定回收 ${row.address}${row.hostname ? '（' + row.hostname + '）' : ''}？`)) {
    return
  }
  await guard(async () => {
    await assetsApi.release(row.id);
    flash(`已回收 ${row.address}`);
    await Promise.all([loadSubnets(), loadIps()]);
  });
}

// ---------------------------------------------------------------------------
function mountAi() {
  if (aiMounted || !aiHost.value) return
  aiMounted = true;
  mountAiAssistant(aiHost.value, {
    apiBase: '/api/ai',
    surface: 'app',
    title: 'AI 助手',
    chatUrl: '/api/ai/chat/',
    capabilitiesUrl: '/api/ai/capabilities/',
    confirmUrlTemplate: '/api/ai/actions/{id}/confirm/',
    rejectUrlTemplate: '/api/ai/actions/{id}/reject/',
    getToken: () => getToken(),
    refresh: refreshSession,
    getPageContext: () => ({ page: 'ipam', summary: contextSummary() }),
    user: { username: user.value },
  });
}

nS(authed, async (value) => {
  if (value) {
    await t3();
    mountAi();
  }
});

nS(zoneId, async () => {
  if (!authed.value) return
  await guard(async () => {
    if (!zoneId.value) {
      await loadSubnets();
    } else {
      const payload = await assetsApi.subnets();
      subnets.value = payload.data.rows.filter((s) => String(s.zone_id) === String(zoneId.value));
    }
    // 换区域后原来的子网可能不在列表里了，清空选择
    subnetId.value = '';
    page.value = 1;
    await loadIps();
  });
});

// 单独监听子网：只刷新列表，绝不能反过来清空 subnetId
nS(subnetId, async () => {
  if (!authed.value) return
  page.value = 1;
  await guard(loadIps);
});

async function searchIps() {
  page.value = 1;
  await guard(loadIps);
}

lx(async () => {
  if (authed.value) {
    await loadAll();
    await t3();
    mountAi();
  }
});

return (_ctx, _cache) => {
  return (!authed.value)
    ? (ie(), io("div", _hoisted_1, [
        ig(LoginPanel, {
          ref_key: "loginPanel",
          ref: loginPanel,
          onSubmit: onLogin
        }, null, 512 /* NEED_PATCH */)
      ]))
    : (ie(), io("div", _hoisted_2, [
        ih("header", _hoisted_3, [
          _cache[15] || (_cache[15] = ih("div", { class: "brand" }, [
            ih("span", { class: "brand-mark" }, "IP"),
            ih("div", null, [
              ih("h1", null, "网络资产管理"),
              ih("p", null, "IP 分配 · 子网规划 · 区域概览")
            ])
          ], -1 /* CACHED */)),
          ih("div", _hoisted_4, [
            ih("span", _hoisted_5, eu(user.value), 1 /* TEXT */),
            ih("button", {
              class: "btn ghost small",
              type: "button",
              onClick: logout
            }, "退出")
          ])
        ]),
        ih("div", _hoisted_6, [
          ih("div", _hoisted_7, [
            ih("button", {
              class: Y(['tab', tab.value === 'ip' ? 'active' : '']),
              onClick: _cache[0] || (_cache[0] = $event => (tab.value = 'ip'))
            }, "IP 资产", 2 /* CLASS */),
            ih("button", {
              class: Y(['tab', tab.value === 'subnet' ? 'active' : '']),
              onClick: _cache[1] || (_cache[1] = $event => (tab.value = 'subnet'))
            }, "子网", 2 /* CLASS */)
          ]),
          ih("div", _hoisted_8, [
            nf(ih("select", {
              "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((zoneId).value = $event))
            }, [
              _cache[16] || (_cache[16] = ih("option", { value: "" }, "全部区域", -1 /* CACHED */)),
              (ie(true), io(r8, null, lD(zones.value, (zone) => {
                return (ie(), io("option", {
                  key: zone.id,
                  value: zone.id
                }, eu(zone.zone), 9 /* TEXT, PROPS */, _hoisted_9))
              }), 128 /* KEYED_FRAGMENT */))
            ], 512 /* NEED_PATCH */), [
              [su, zoneId.value]
            ]),
            (tab.value === 'ip')
              ? nf((ie(), io("select", {
                  key: 0,
                  "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((subnetId).value = $event))
                }, [
                  _cache[17] || (_cache[17] = ih("option", { value: "" }, "全部子网", -1 /* CACHED */)),
                  (ie(true), io(r8, null, lD(subnets.value, (subnet) => {
                    return (ie(), io("option", {
                      key: subnet.id,
                      value: subnet.id
                    }, eu(subnet.cidr), 9 /* TEXT, PROPS */, _hoisted_10))
                  }), 128 /* KEYED_FRAGMENT */))
                ], 512 /* NEED_PATCH */)), [
                  [su, subnetId.value]
                ])
              : ib("v-if", true),
            (tab.value === 'ip')
              ? nf((ie(), io("input", {
                  key: 1,
                  "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((keyword).value = $event)),
                  placeholder: "搜索 IP / 主机名",
                  onKeyup: sb(searchIps, ["enter"])
                }, null, 544 /* NEED_HYDRATION, NEED_PATCH */)), [
                  [si, keyword.value]
                ])
              : ib("v-if", true),
            (tab.value === 'ip' && caps.value.can_allocate)
              ? (ie(), io("button", {
                  key: 2,
                  class: "btn primary",
                  type: "button",
                  onClick: openAllocate
                }, " 分配 IP "))
              : ib("v-if", true),
            (tab.value === 'ip' && caps.value.can_allocate)
              ? (ie(), io("button", {
                  key: 3,
                  class: "btn",
                  type: "button",
                  onClick: _cache[5] || (_cache[5] = $event => (showReserve.value = true))
                }, " 保留 IP "))
              : ib("v-if", true),
            (tab.value === 'ip' && caps.value.can_allocate)
              ? (ie(), io("button", {
                  key: 4,
                  class: "btn",
                  type: "button",
                  onClick: _cache[6] || (_cache[6] = $event => (showImport.value = true))
                }, " 批量导入 "))
              : ib("v-if", true),
            (tab.value === 'subnet')
              ? (ie(), io(r8, { key: 5 }, [
                  (caps.value.can_manage_zone)
                    ? (ie(), io("button", {
                        key: 0,
                        class: "btn",
                        type: "button",
                        onClick: _cache[7] || (_cache[7] = $event => (showZone.value = true))
                      }, " 新建区域 "))
                    : ib("v-if", true),
                  (caps.value.can_manage_subnet)
                    ? (ie(), io("button", {
                        key: 1,
                        class: "btn primary",
                        type: "button",
                        onClick: openCreateSubnet
                      }, " 新建子网 "))
                    : ib("v-if", true)
                ], 64 /* STABLE_FRAGMENT */))
              : ib("v-if", true)
          ])
        ]),
        (error.value)
          ? (ie(), io("p", _hoisted_11, eu(error.value), 1 /* TEXT */))
          : ib("v-if", true),
        (toast.value)
          ? (ie(), io("p", _hoisted_12, eu(toast.value), 1 /* TEXT */))
          : ib("v-if", true),
        ih("main", _hoisted_13, [
          (tab.value === 'ip')
            ? (ie(), is(IpTable, {
                key: 0,
                rows: ips.value,
                loading: loading.value,
                "can-release": caps.value.can_allocate,
                onRelease: release,
                onHistory: openHistory
              }, null, 8 /* PROPS */, ["rows", "loading", "can-release"]))
            : (tab.value === 'subnet')
              ? (ie(), is(SubnetTable, {
                  key: 1,
                  rows: subnets.value,
                  loading: loading.value,
                  "can-manage": caps.value.can_manage_subnet,
                  onEdit: openEditSubnet,
                  onDelete: removeSubnet
                }, null, 8 /* PROPS */, ["rows", "loading", "can-manage"]))
              : ib("v-if", true),
          (tab.value === 'ip' && total.value > 0)
            ? (ie(), io("div", _hoisted_14, [
                ih("span", _hoisted_15, "共 " + eu(total.value) + " 条", 1 /* TEXT */),
                ih("div", _hoisted_16, [
                  ih("button", {
                    class: "btn ghost small",
                    disabled: page.value <= 1,
                    onClick: _cache[8] || (_cache[8] = $event => (gotoPage(page.value - 1)))
                  }, " 上一页 ", 8 /* PROPS */, _hoisted_17),
                  ih("span", _hoisted_18, eu(page.value) + " / " + eu(pages.value), 1 /* TEXT */),
                  ih("button", {
                    class: "btn ghost small",
                    disabled: page.value >= pages.value,
                    onClick: _cache[9] || (_cache[9] = $event => (gotoPage(page.value + 1)))
                  }, " 下一页 ", 8 /* PROPS */, _hoisted_19)
                ])
              ]))
            : ib("v-if", true)
        ]),
        (showAllocate.value)
          ? (ie(), is(AllocateDialog, {
              key: 2,
              subnets: subnets.value,
              "default-subnet-id": subnetId.value,
              onSubmit: submitAllocate,
              onClose: _cache[10] || (_cache[10] = $event => (showAllocate.value = false))
            }, null, 8 /* PROPS */, ["subnets", "default-subnet-id"]))
          : ib("v-if", true),
        (showZone.value)
          ? (ie(), is(ZoneDialog, {
              key: 3,
              onSubmit: createZone,
              onClose: _cache[11] || (_cache[11] = $event => (showZone.value = false))
            }))
          : ib("v-if", true),
        (showReserve.value)
          ? (ie(), is(ReserveDialog, {
              key: 4,
              subnets: subnets.value,
              "default-subnet-id": subnetId.value,
              onSubmit: submitReserve,
              onClose: _cache[12] || (_cache[12] = $event => (showReserve.value = false))
            }, null, 8 /* PROPS */, ["subnets", "default-subnet-id"]))
          : ib("v-if", true),
        (showImport.value)
          ? (ie(), is(ImportDialog, {
              key: 5,
              subnets: subnets.value,
              "default-subnet-id": subnetId.value,
              onSubmit: submitImport,
              onClose: _cache[13] || (_cache[13] = $event => (showImport.value = false))
            }, null, 8 /* PROPS */, ["subnets", "default-subnet-id"]))
          : ib("v-if", true),
        (showHistory.value)
          ? (ie(), is(HistoryDialog, {
              key: 6,
              address: historyAddress.value,
              rows: historyRows.value,
              loading: historyLoading.value,
              onClose: _cache[14] || (_cache[14] = $event => (showHistory.value = false))
            }, null, 8 /* PROPS */, ["address", "rows", "loading"]))
          : ib("v-if", true),
        (showSubnet.value)
          ? (ie(), is(SubnetDialog, {
              key: 7,
              zones: zones.value,
              subnet: editingSubnet.value,
              onSubmit: createSubnet,
              onClose: closeSubnetDialog
            }, null, 8 /* PROPS */, ["zones", "subnet"]))
          : ib("v-if", true),
        ih("div", {
          id: "ai-admin-root",
          ref_key: "aiHost",
          ref: aiHost
        }, null, 512 /* NEED_PATCH */)
      ]))
}
}

};

sT(App).mount('#spa-root');
