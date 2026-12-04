/* Banc d'essai des calculs de Gabarit (poids lourds) — « node tests/banc-calculs.js ».
   Les fonctions sont prises telles quelles dans app/index.html (aucune copie), sans charger la carte.
   A : valeurs recopiées à la main (Code de la route, calendrier, unités OSM) ; B : double calcul ; C : cohérence.
   Un seul cas faux = code de sortie 1. GABARIT_FAUX=1 fausse un cas exprès. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const src = fs.readFileSync(path.join(__dirname, '..', 'app', 'index.html'), 'utf8');
function extraire(nom) {
  const i = src.indexOf('function ' + nom + '(');
  if (i < 0) throw new Error('fonction introuvable : ' + nom);
  let j = src.indexOf('{', src.indexOf(')', i)), n = 0;
  for (; j < src.length; j++) { if (src[j] === '{') n++; else if (src[j] === '}' && --n === 0) break; }
  return src.slice(i, j + 1);
}
function ligneConst(nom) { const i = src.indexOf('const ' + nom + '='); if (i < 0) throw new Error('constante introuvable : ' + nom); return src.slice(i, src.indexOf('\n', i)); }
function blocConst(nom) { const i = src.indexOf('const ' + nom + '=['); let j = i, n = 0; for (; j < src.length; j++) { if (src[j] === '[') n++; else if (src[j] === ']' && --n === 0) break; } return src.slice(i, j + 2); }
const code = [ligneConst('ER'), ligneConst('dstr'), ligneConst('parseD'), ligneConst('SPEEDZ'), ligneConst('_hol'), ligneConst('DRIVE_MAX'), blocConst('MATERIALS'),
  ...['hav', 'distToSeg', 'pointInZone', 'zoneArea', 'parseMeters', 'parseTonnes', 'parseSpeed', 'effSpeed', 'legalLimits', 'teInfo', 'easter', 'holidays', 'defaultSummer', 'summerDates', 'hm', 'banWindows', 'driveTimeline', 'tripCost', 'rotCalc'].map(extraire)].join('\n');
const ctx = {console}; vm.createContext(ctx);
vm.runInContext(`const nf=(n,d=1)=>Number(n||0).toLocaleString('fr-FR',{maximumFractionDigits:d});
  var S={settings:{fuel:1.70,driver:38,toll:0.28,kmCost:0.15,empty:80,dayH:9,co2:3.10},calendar:{summer:{enabled:true,dates:{}},extras:[],derogs:[]}};
  ${code}
  this.F={hav,distToSeg,pointInZone,zoneArea,parseMeters,parseTonnes,parseSpeed,effSpeed,legalLimits,teInfo,easter,holidays,defaultSummer,banWindows,driveTimeline,tripCost,rotCalc,dstr,S:()=>S};`, ctx);
const F = ctx.F, FAUX = process.env.GABARIT_FAUX === '1';
let ok = 0, ko = 0; const echecs = [];
function cas(g, nom, obtenu, attendu, tol) {
  const bon = typeof attendu === 'number' ? Math.abs(obtenu - attendu) <= (tol ?? 1e-9) : JSON.stringify(obtenu) === JSON.stringify(attendu);
  if (bon) ok++; else { ko++; echecs.push(`${g} ${nom}`); }
  console.log(`  ${bon ? '✔' : '✘'} ${g} ${nom}${bon ? '' : ` — obtenu ${JSON.stringify(obtenu)}, attendu ${JSON.stringify(attendu)}`}`);
}
const veh = (o) => Object.assign({combo: 'porteur', axles: 2, weight: 19, width: 2.55, length: 10, height: 3.8}, o);

console.log('A. Valeurs de référence');
/* Code de la route R312-4 (poids), R312-10 / R312-11 (largeur 2,55 m, longueurs 12 / 16,5 / 18,75 m) */
cas('A1', 'Porteur 2 essieux : 19 t', F.legalLimits(veh()).weight, 19);
cas('A2', 'Porteur 3 essieux : 26 t ; 4 essieux : 32 t', [F.legalLimits(veh({axles: 3})).weight, F.legalLimits(veh({axles: 4})).weight], [26, 32]);
cas('A3', 'Ensemble articulé 5 essieux : 44 t, 16,5 m', [F.legalLimits(veh({combo: 'articule', axles: 5})).weight, F.legalLimits(veh({combo: 'articule', axles: 5})).length], [44, 16.5]);
cas('A4', 'Train routier : 18,75 m ; largeur maxi 2,55 m', [F.legalLimits(veh({combo: 'train', axles: 5})).length, F.legalLimits(veh()).width], [18.75, 2.55]);
/* Transport exceptionnel (arrêté du 4 mai 2006) : 1re cat. ≤ 3 m / ≤ 20 m / ≤ 48 t ; 2e ≤ 4 m / ≤ 25 m / ≤ 72 t ; 3e au-delà */
cas('A5', 'Largeur 2,90 m → 1re catégorie', F.teInfo(veh({width: 2.9})).cat, FAUX ? 2 : 1);
cas('A6', 'Largeur 3,50 m → 2e catégorie', F.teInfo(veh({width: 3.5})).cat, 2);
cas('A7', 'Largeur 4,20 m → 3e catégorie', F.teInfo(veh({width: 4.2})).cat, 3);
cas('A8', 'Longueur 22 m → 2e catégorie', F.teInfo(veh({length: 22})).cat, 2);
cas('A9', 'Poids 46 t → 1re catégorie ; 60 t → 2e', [F.teInfo(veh({weight: 46, combo: 'articule', axles: 5})).cat, F.teInfo(veh({weight: 60, combo: 'articule', axles: 5})).cat], [1, 2]);
cas('A10', 'Gabarit normal : pas de transport exceptionnel', F.teInfo(veh()).cat, 0);
cas('A11', 'Porteur 2 essieux à 22 t : surcharge à l’essieu signalée', F.teInfo(veh({weight: 22})).overAxles, true);
/* Pâques (calendrier grégorien) : 20/04/2025, 05/04/2026, 28/03/2027, 16/04/2028 */
cas('A12', 'Pâques 2025, 2026, 2027, 2028', [2025, 2026, 2027, 2028].map((y) => F.dstr(F.easter(y))), ['2025-04-20', '2026-04-05', '2027-03-28', '2028-04-16']);
const h26 = F.holidays(2026);
cas('A13', '2026 : lundi de Pâques 6/04, Ascension 14/05, Pentecôte 25/05', [h26.get('2026-04-06'), h26.get('2026-05-14'), h26.get('2026-05-25')], ['Lundi de Pâques', 'Ascension', 'Lundi de Pentecôte']);
cas('A14', '11 jours fériés par an', h26.size, 11);
cas('A15', 'Samedis de juillet-août 2026 : 9 (du 4/07 au 29/08)', F.defaultSummer(2026), ['2026-07-04', '2026-07-11', '2026-07-18', '2026-07-25', '2026-08-01', '2026-08-08', '2026-08-15', '2026-08-22', '2026-08-29']);
/* Arrêté du 16 avril 2021 : PL > 7,5 t interdits du samedi 22 h au dimanche 22 h, et de la veille 22 h au jour férié 22 h */
const w = F.banWindows(new Date(2026, 11, 6, 10), new Date(2026, 11, 6, 12)).filter((x) => x.type === 'dim');
cas('A16', 'Dimanche 6/12/2026 : interdiction du samedi 22 h au dimanche 22 h', w.map((x) => [x.from.toString().slice(0, 21), x.to.toString().slice(0, 21)]), [[new Date(2026, 11, 5, 22).toString().slice(0, 21), new Date(2026, 11, 6, 22).toString().slice(0, 21)]]);
const w2 = F.banWindows(new Date(2027, 4, 1, 10), new Date(2027, 4, 2, 10)).filter((x) => x.type === 'dim');
cas('A17', '1er mai 2027 (samedi) + dimanche : une seule interdiction du vendredi 22 h au dimanche 22 h', [w2.length, w2[0] && F.dstr(w2[0].from), w2[0] && w2[0].from.getHours(), w2[0] && F.dstr(w2[0].to)], [1, '2027-04-30', 22, '2027-05-02']);
const w3 = F.banWindows(new Date(2026, 7, 15, 9), new Date(2026, 7, 15, 11));
cas('A18', 'Samedi 15 août 2026 : jour férié ET samedi d’été (7 h – 19 h)', [w3.some((x) => x.type === 'dim'), w3.some((x) => x.type === 'sat')], [true, true]);
/* Unités OpenStreetMap */
cas('A19', 'Hauteur « 13\'6" » = 4,11 m', F.parseMeters('13\'6"'), 4.11);
cas('A20', 'Hauteurs « 3,8 m », « 380 cm », « 4.2 »', [F.parseMeters('3,8 m'), F.parseMeters('380 cm'), F.parseMeters('4.2')], [3.8, 3.8, 4.2]);
cas('A21', 'Hauteur « none » → pas de limite', F.parseMeters('none'), null);
cas('A22', 'Poids « 3500 kg » = 3,5 t ; « 19 t » = 19 t', [F.parseTonnes('3500 kg'), F.parseTonnes('19 t')], [3.5, 19]);
cas('A23', 'Vitesses « fr:urban » 50, « 50 mph » 80, « 90;70 » 70', [F.parseSpeed('fr:urban'), F.parseSpeed('50 mph'), F.parseSpeed('90;70')], [50, 80, 70]);
/* R413-8 : PL > 12 t : 90 km/h sur autoroute, 80 sur route à chaussées séparées ; 3,5 – 12 t : 110 / 100 */
cas('A24', 'PL 19 t sur autoroute à 130 → 90 km/h', F.effSpeed({highway: 'motorway', maxspeed: '130'}, veh()).eff, 90);
cas('A25', 'PL 19 t sur voie express à 110 → 80 km/h', F.effSpeed({highway: 'trunk', maxspeed: '110'}, veh()).eff, 80);
cas('A26', 'Camion 10 t sur autoroute → 110 km/h', F.effSpeed({highway: 'motorway', maxspeed: '130'}, veh({weight: 10})).eff, 110);
cas('A27', 'Panneau 70 en agglomération : 70 retenu', F.effSpeed({highway: 'primary', maxspeed: '70'}, veh()).eff, 70);

console.log('\nB. Double calcul');
/* distance : haversine du logiciel comparée à la loi des cosinus sphérique (R = 6 371 km) */
const cosLaw = (a, b) => { const r = Math.PI / 180; return 6371000 * Math.acos(Math.sin(a[0] * r) * Math.sin(b[0] * r) + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.cos((b[1] - a[1]) * r)); };
[[[48.8566, 2.3522], [45.764, 4.8357], 'Paris – Lyon'], [[43.8764, 5.3983], [43.9493, 4.8055], 'Apt – Avignon'], [[43.2965, 5.3698], [44.8378, -0.5792], 'Marseille – Bordeaux']].forEach(([p, q, n]) => cas('B1', `${n} : ${(cosLaw(p, q) / 1000).toFixed(1)} km`, F.hav(p, q), cosLaw(p, q), 1));
cas('B2', '1° de latitude = 111,19 km', F.hav([45, 5], [46, 5]) / 1000, 2 * Math.PI * 6371 / 360, 1e-6);
cas('B3', 'Point à 100 m d’un tronçon de route (≈ 0,0009° de latitude)', F.distToSeg([45.0009, 5.005], [45, 5], [45, 5.01]), 0.0009 * 111320, 0.01);
cas('B4', 'Zone ronde de 100 m : 31 416 m²', F.zoneArea({geom: {type: 'circle', r: 100}}), Math.PI * 1e4, 1e-6);
cas('B5', 'Point à 90 m du centre : dans la zone de 100 m', F.pointInZone(45.00081, 5, {geom: {type: 'circle', lat: 45, lng: 5, r: 100}}), true);
/* coût : 100 km dont 40 km de péage, 1 h 30, 35 L/100, gazole 1,70 €, péage 0,28 €/km, chauffeur 38 €/h, usure 0,15 €/km */
const c = F.tripCost({dist: 100000, dur: 5400, tollM: 40000}, veh({conso: 35}));
cas('B6', 'Aller : 59,50 + 11,20 + 57,00 + 15,00 = 142,70 €', c.aller.total, 142.7, 1e-6);
cas('B7', 'Retour à vide (80 % du gazole) : 47,60 + 11,20 + 57 + 15 = 130,80 €', c.retour.total, 130.8, 1e-6);
cas('B8', 'CO₂ aller-retour : (35 + 28) L × 3,10 = 195,3 kg', c.co2, 195.3, 1e-6);
/* rotations : 100 m³ de gravier (1,55 t/m³ = 155 t), camion 19 t de charge utile, benne 12 m³ */
const rc = F.rotCalc([{mat: 'gravier', qty: 100, unit: 'm3'}, {mat: 'pouzzolane', qty: 30, unit: 't'}], veh({payload: 19, volume: 12}), {dist: 30000, dur: 2400, tollM: 0});
cas('B9', 'Gravier 155 t : 9 rotations (155/19 = 8,2 → 9 ; 100/12 = 8,3 → 9)', rc.lines[0].rot, 9);
cas('B10', 'Pouzzolane 30 t = 33,3 m³ : 3 rotations, limitées par la benne', [rc.lines[1].rot, rc.lines[1].limit], [3, 'volume de benne']);
/* temps de conduite (règlement CE 561/2006) : 10 h de conduite → pause 45 min à 4 h 30, repos 11 h à 9 h */
const dt = F.driveTimeline({dur: 36000, steps: [{dur: 36000, km: 0, dist: 900000, name: 'A7'}]});
cas('B11', '10 h de conduite : une pause puis un repos journalier', dt.pauses.map((p) => [p.type, p.clock / 3600]), [['pause', 4.5], ['repos', 9.75]]);
cas('B12', 'Durée totale : 10 h + 45 min + 11 h = 21 h 45', dt.total / 3600, 21.75, 1e-9);
cas('B13', '4 h de conduite : aucune pause', F.driveTimeline({dur: 14400, steps: [{dur: 14400, km: 0, dist: 300000}]}).pauses.length, 0);

console.log('\nC. Cohérence');
cas('C1', 'Distance symétrique', F.hav([43.9, 5.4], [44.1, 4.9]), F.hav([44.1, 4.9], [43.9, 5.4]), 1e-9);
cas('C2', 'Camion de 7,5 t sur autoroute sans panneau : 110 km/h', F.effSpeed({highway: 'motorway'}, veh({weight: 7.5})).eff, 110);
cas('C3', 'Une fourgonnette de 3,5 t n’est pas bridée', F.effSpeed({highway: 'motorway', maxspeed: '130'}, veh({weight: 3.5})).eff, 130);
const c2 = F.tripCost({dist: 200000, dur: 10800, tollM: 80000}, veh({conso: 35}));
cas('C4', 'Trajet double : coût double', c2.ar, 2 * c.ar, 1e-6);
F.S().calendar.summer.enabled = false;
cas('C5', 'Samedis d’été désactivés : plus de fenêtre « samedi d’été »', F.banWindows(new Date(2026, 7, 8, 9), new Date(2026, 7, 8, 11)).some((x) => x.type === 'sat'), false);

const res = {logiciel: 'Gabarit', date: new Date().toISOString(), ok: ko === 0, justes: ok, faux: ko, echecs};
fs.writeFileSync(path.join(__dirname, '..', 'controle-calculs.json'), JSON.stringify(res, null, 1));
console.log(`\n${ko ? '❌' : '✅'} Banc des calculs de Gabarit : ${ok} cas justes, ${ko} faux`);
process.exit(ko ? 1 : 0);
