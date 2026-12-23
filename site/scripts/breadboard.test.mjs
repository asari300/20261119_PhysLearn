// node --test site/scripts/breadboard.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../public/breadboard/index.html', import.meta.url), 'utf8');
const core = html.match(/\/\* core:begin[\s\S]*?\/\* core:end \*\//)[0];
const { validate, netlist, check, EXAMPLES, parseHole } =
  new Function(core + 'return {validate, netlist, check, EXAMPLES, parseHole}')();

const clone = k => structuredClone(EXAMPLES[k].state);
const ng = (state, ref) => check(validate(state), ref).filter(c => !c.ok).map(c => c.id);
const net = (state, type, pin) => netlist(state).find(n => n.pins.some(p => p.type === type && p.pin === pin));
const names = n => n.pins.map(p => p.name + ' ' + p.pin).sort();

test('穴: 30 行、電源レールは 25 穴', () => {
  assert.ok(parseHole('a1') && parseHole('j30') && parseHole('L+2') && parseHole('R-30'));
  for (const bad of ['a0', 'a31', 'k1', 'L+1', 'L+7', '__proto__']) assert.equal(parseHole(bad), null, bad);
  assert.equal(['L+', 'L-', 'R+', 'R-'].flatMap(c => Array.from({length: 30}, (_, i) => parseHole(c + (i + 1)))).filter(Boolean).length, 100);
});

test('お手本は読み込めて、自分自身との検査が全部通る', () => {
  for (const [k, e] of Object.entries(EXAMPLES)) assert.deepEqual(ng(clone(k), e.state), [], k);
});

test('モーターのお手本は 03 章の配線', () => {
  const s = clone('motors');
  for (const [x, d] of [['D0', 'AIN1'], ['D1', 'AIN2'], ['D2', 'BIN1'], ['D3', 'BIN2'], ['3V3', 'VCC']])
    assert.deepEqual(names(net(s, 'xiao', x)), ['DRV8835 ' + d, 'XIAO ' + x]);
  assert.deepEqual(names(net(s, 'xiao', 'GND')), ['DRV8835 GND', 'DRV8835 MODE', 'XIAO GND', '電池 単3×4 -']);
  assert.deepEqual(names(net(s, 'drv', 'VM')), ['DRV8835 VM', '電池 単3×4 +']);
  for (const [o, m] of [['AOUT1', 'モーター1 1'], ['AOUT2', 'モーター1 2'], ['BOUT1', 'モーター2 1'], ['BOUT2', 'モーター2 2']])
    assert.deepEqual(names(net(s, 'drv', o)), ['DRV8835 ' + o, m]);
});

test('短絡・電源の混ざり・GND の分離・お手本との差を見つける', () => {
  const short = clone('meter');
  short.wires.push({a: 'L+10', b: 'L-10', color: 'red'});
  assert.deepEqual(ng(short), ['short']);

  for (const xiaoPin of ['i2', 'i4']) { // 5V, 3V3
    const s = clone('motors');
    if (xiaoPin === 'i4') s.wires = s.wires.filter(w => w.a !== 'j4');
    s.wires.push({a: 'b14', b: xiaoPin, color: 'red'}); // 電池 + の行
    assert.ok(ng(s).includes('power'), xiaoPin);
  }

  const split = clone('motors');
  split.wires = split.wires.filter(w => w.a !== 'j3');
  assert.deepEqual(ng(split), ['gnd']);
  assert.deepEqual(ng(split, EXAMPLES.motors.state), ['gnd', 'diff']);

  const servo = clone('servo'); // サーボの GND だけ忘れる
  servo.wires = servo.wires.filter(w => w.a !== 'p3:GND');
  assert.deepEqual(ng(servo), ['gnd']);
});

// XIAO を 1 行目、DRV8835 を 14 行目に置いた盤。穴の名前は、その端子と同じ組の空き穴
const AT = {'5V':'j1', GND:'j2', '3V3':'j3', D10:'j4', D0:'a1', D1:'a2',
  VM:'a14', AOUT1:'a15', AOUT2:'a16', DGND:'a19', VCC:'j14', MODE:'j15', AIN1:'j16',
  'BAT+':'p3:+', 'BAT-':'p3:-', SIG:'p4:信号', 'V+':'p4:V+', SGND:'p4:GND', M1:'p5:1', M2:'p5:2'};
const board = (pairs, extra = []) => ({v:1,
  parts:[{id:'p1', type:'xiao', row:1}, {id:'p2', type:'drv', row:14}, {id:'p3', type:'battery', slot:1},
    {id:'p4', type:'servo', slot:2}, {id:'p5', type:'motor', slot:3}, ...extra],
  wires:pairs.map(([a, b]) => ({a:AT[a] ?? a, b:AT[b] ?? b, color:'red'}))});

test('監査の誤り配線（指摘 17・18）は、お手本と比べなくても NG', () => {
  const cases = [
    ['サーボ V+ を 5V から', 'pair', [['V+', '5V']]],
    ['サーボ V+ を 3V3 から', 'pair', [['V+', '3V3']]],
    ['DRV8835 VM を 5V から', 'pair', [['VM', '5V']]],
    ['DRV8835 VM を 3V3 から', 'pair', [['VM', '3V3']]],
    ['電池 + を D0 へ', 'pair', [['BAT+', 'D0']]],
    ['電池 + をサーボの信号へ', 'pair', [['BAT+', 'SIG']]],
    ['電池 + を AIN1 へ', 'pair', [['BAT+', 'AIN1']]],
    ['電池 + を MODE へ', 'pair', [['BAT+', 'MODE']]],
    ['電池 + を VCC へ', 'pair', [['BAT+', 'VCC']]],
    ['電池 + を 5V へ', 'power', [['BAT+', '5V']]],
    ['D0 を GND へ', 'pair', [['D0', 'GND']]],
    ['D0 を 3V3 へ', 'pair', [['D0', '3V3']]],
    ['D0 を 5V へ', 'pair', [['D0', '5V']]],
    ['D0 と D1 を直結', 'pair', [['D0', 'D1']]],
    ['AIN1 を 5V へ', 'pair', [['AIN1', '5V']]],
    ['AOUT1 と AOUT2 を直結', 'pair', [['AOUT1', 'AOUT2']]],
    ['AOUT1 を GND へ', 'pair', [['AOUT1', 'DGND']]],
    ['モーターを D0 と GND に', 'pair', [['M1', 'D0'], ['M2', 'GND']]],
    ['モーターを電池に直結', 'pair', [['M1', 'BAT+'], ['M2', 'BAT-']]],
    ['モーターを 3V3 に', 'pair', [['M1', '3V3']]],
    ['サーボの GND を電池 + へ', 'short', [['SGND', 'BAT+']]],
    ['抵抗の無い LED（D10 と GND）', 'led', [['D10', 'b25'], ['GND', 'b27']], [{id:'p6', type:'led', at:['a25', 'a27']}]],
    ['抵抗の無い LED 2 個の直列', 'led', [['D10', 'b24'], ['GND', 'b28']], [{id:'p6', type:'led', at:['a24', 'a26']}, {id:'p7', type:'led', at:['c26', 'a28']}]],
    ['コンデンサーが逆', 'cap', [['BAT+', 'b27'], ['BAT-', 'b25']], [{id:'p6', type:'cap', at:['a25', 'a27']}]],
  ];
  for (const [name, id, pairs, extra] of cases) assert.ok(ng(board(pairs, extra)).includes(id), name + ': ' + ng(board(pairs, extra)));
  // モーターの直結は、測定のためと分かる文面にする
  assert.match(check(board([['M1', 'BAT+']])).find(c => c.id === 'pair').msg, /ドライバーを通していない。ストール電流の測定のときだけ/);
});

test('正しい配線は NG にしない', () => {
  assert.deepEqual(ng(board([])), []);
  // 抵抗を通した LED、正しい向きのコンデンサー、MODE を GND、入力を 3V3、テスターはどこでもよい
  assert.deepEqual(ng(board([['D10', 'b24'], ['GND', 'b30'], ['BAT+', 'b21'], ['BAT-', 'c30'], ['MODE', 'b19'], ['c19', 'd30'], ['AIN1', '3V3'], ['p6:V', 'D0']],
    [{id:'p6', type:'tester', slot:5}, {id:'p7', type:'resistor', at:['a24', 'a26']}, {id:'p8', type:'led', at:['c26', 'a30']}, {id:'p9', type:'cap', at:['a21', 'e30']}])), []);
});

test('お手本との差は、穴の位置とモーター・抵抗の足の向きに依らない', () => {
  const s = clone('motors');
  s.parts.find(p => p.id === 'p1').row = 1; // XIAO を 1 行上へ。線も追う
  const up = at => at.replace(/^([a-ej])([2-5])$/, (_, c, r) => c + (r - 1)).replace('i3', 'i2');
  s.wires = s.wires.map(w => ({...w, a: up(w.a), b: up(w.b)}));
  [s.wires[10].a, s.wires[11].a] = [s.wires[11].a, s.wires[10].a];
  assert.deepEqual(ng(s, EXAMPLES.motors.state), []);
  const led = clone('led');
  led.parts[1].at.reverse();
  assert.deepEqual(ng(led, EXAMPLES.led.state), []);
  led.parts[2].at.reverse(); // LED は向きがある
  assert.deepEqual(ng(led, EXAMPLES.led.state), ['diff']);
});

test('信用できない入力を断る', () => {
  const base = () => clone('led');
  const cases = [
    null, 1, 'x', {v: 2, parts: [], wires: []}, {v: 1, parts: {}, wires: []},
    {...base(), parts: [{id: 'p1', type: '__proto__', row: 1}]},
    {...base(), parts: [{id: 'p1', type: 'constructor', row: 1}]},
    {...base(), parts: [{id: '<img>', type: 'xiao', row: 1}]},
    {...base(), parts: [{id: 'p1', type: 'xiao', row: 25}]},
    {...base(), parts: [{id: 'p1', type: 'xiao', row: 1.5}]},
    {...base(), parts: [{id: 'p1', type: 'battery', slot: 8}]},
    {...base(), wires: [{a: 'a1', b: 'a2', color: 'toString'}]},
    {...base(), wires: [{a: 'a1', b: 'p9:+', color: 'red'}]},
    {...base(), wires: [{a: 'd2', b: 'a1', color: 'red'}]}, // XIAO の足がある穴
    {...base(), wires: [{a: 'e3', b: 'a1', color: 'red'}]}, // XIAO の下
    {...base(), wires: Array(201).fill({a: 'a1', b: 'a2', color: 'red'})},
  ];
  for (const c of cases) assert.throws(() => validate(c), /読み込めません/, JSON.stringify(c)?.slice(0, 80));
  const extra = validate({...base(), html: '<b>', parts: [{id: 'p1', type: 'xiao', row: 1, name: '<b>'}], wires: []});
  assert.deepEqual(extra, {v: 1, parts: [{id: 'p1', type: 'xiao', row: 1}], wires: []});
});

test('HTML は外部を読み込まず、innerHTML を使わない', () => {
  assert.doesNotMatch(html, /innerHTML|insertAdjacentHTML|document\.write/);
  assert.doesNotMatch(html, /(src|href)\s*=\s*["']https?:|@import|fetch\(/);
});
