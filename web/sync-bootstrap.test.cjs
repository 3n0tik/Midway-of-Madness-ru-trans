'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {parse,capture}=require('./sync-bootstrap.js');
const code='ab'.repeat(32);
test('one-use handoff only connects to an explicitly validated IPv4 loopback port',()=>{
 assert.deepEqual(parse('#progress?midwayPair='+code+'&port=57322'),{code,endpoint:'http://127.0.0.1:57322'});
 assert.equal(parse('#home'),null);
 assert.equal(parse('#progress?filter=done'),null);
 for(const tail of ['&port=80','&port=65536','&port=57321&port=57322','&port=127.0.0.1:57321','&host=evil.example','&redirect=https://evil.example'])assert.ok(parse('#progress?midwayPair='+code+tail).error);
 for(const hash of ['#home?midwayPair='+code,'#progress?midwayPair=short','#progress?midwayPair='+code+'&midwayPair='+code])assert.ok(parse(hash).error);
});
test('browser address is cleaned before a handoff can be taken, and the code is consumed once',()=>{
 const calls=[],events={};
 const win={location:{hash:'#progress?midwayPair='+code,pathname:'/helper/',search:'?lang=ru'},history:{state:null,replaceState(...args){calls.push(args);}},addEventListener(name,fn){events[name]=fn;}};
 const take=capture(win);
 assert.deepEqual(calls,[[null,'','/helper/?lang=ru#progress']]);
 assert.deepEqual(take(),{code,endpoint:'http://127.0.0.1:57321'});
 assert.equal(take(),null);
 const takeAgain=capture(win);events.pagehide();assert.equal(takeAgain(),null);
});
test('a malformed handoff is removed too, and an address cleanup failure cannot yield a code',()=>{
 const calls=[];
 const win={location:{hash:'#progress?midwayPair=bad',pathname:'/helper/',search:''},history:{state:null,replaceState(...args){calls.push(args);}},addEventListener(){}};
 assert.ok(capture(win)().error);
 assert.equal(calls[0][2],'/helper/#progress');
 win.location.hash='#progress?midwayPair='+code;
 win.history.replaceState=()=>{throw Error('history unavailable');};
 const result=capture(win)();assert.ok(result.error);assert.equal(result.code,undefined);
});
test('pasting a helper link into an existing tab cleans the address before notifying the UI',()=>{
 const events={},calls=[];
 const win={location:{hash:'#home',pathname:'/helper/',search:''},history:{state:null,replaceState(_state,_title,url){calls.push('clean');win.location.hash=url.slice(url.indexOf('#'));}},Event:class{constructor(type){this.type=type;}},addEventListener(name,fn){events[name]=fn;},dispatchEvent(event){calls.push(event.type);}};
 const take=capture(win);assert.equal(take(),null);
 win.location.hash='#progress?midwayPair='+code+'&port=57322';events.hashchange();
 assert.deepEqual(calls,['clean','midway-sync-handoff']);
 assert.equal(win.location.hash,'#progress');
 assert.equal(take().endpoint,'http://127.0.0.1:57322');assert.equal(take(),null);
 events.hashchange();assert.equal(calls.length,2,'Ordinary navigation must not reconnect');
});
