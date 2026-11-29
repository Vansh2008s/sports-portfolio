import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {selectPlays,summarize} from '../site/assets/nfl-core.mjs';
import {csv,timecode,parseTimecode,SAMPLE_ENTRIES} from '../site/assets/logger-core.mjs';
const data=JSON.parse(readFileSync(new URL('../site/assets/data/nfl.json',import.meta.url),'utf8'));
for(const row of data.filter_checks){
 const result=summarize(selectPlays(data.plays,row.low,row.high,row.territory,row.season));
 for(const key of ['decisions','attempts','conversions','go_rate','conversion_rate'])assert.equal(result[key],row[key],JSON.stringify(row));
}
assert.deepEqual(summarize([]),{decisions:0,attempts:0,conversions:0,go_rate:null,conversion_rate:null});
assert.equal(timecode(45.125),'00:00:45.125');assert.equal(timecode(3599.9999),'01:00:00.000');
assert.equal(parseTimecode('01:02:03.125'),3723.125);assert.equal(parseTimecode('45.125'),45.125);
assert.equal(parseTimecode('12:30'),750);assert.throws(()=>parseTimecode('-3'));assert.throws(()=>parseTimecode('00:99:00'));
const quoted=csv([{id:'qa',seconds:45.125,tag:'Shot',note:'Fictional QA: "far post", review\nsecond line',source:'sample',video:''}]);
assert(quoted.includes('"Fictional QA: ""far post"", review\nsecond line"'));
assert(csv([{seconds:0,tag:'Bookmark',note:'=1+1',source:'sample',video:''}]).includes('"\'=1+1"'));
writeFileSync(new URL('../examples/logger-core-export.csv',import.meta.url),csv(SAMPLE_ENTRIES));
console.log('Passed all 72 NFL filter combinations, empty denominators, timecode edge cases and CSV quoting/formula protection.');
