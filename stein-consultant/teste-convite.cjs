// Teste local opcional com Node. Usa as mesmas funções da página.
const assert=require('node:assert/strict');
const html=require('node:fs').readFileSync(__dirname+'/index.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const scope={};
require('node:vm').runInNewContext(script.slice(script.indexOf('const brl'),script.indexOf('const sample=')),scope);
const calc=(price,paid)=>scope.proposal('2030-01-31','23:30',price,paid,'Videochamada');
assert.equal(calc('47,30','15.10').balance,3220);
assert.equal(calc('50','0').balance,5000);
assert.equal(calc('50','50').balance,0);
assert.match(calc('50','0').text,/01\/02\/2030 às 00:30/);
for(const pair of [['0','0'],['5','6'],['-5','1'],['1','0.111'],['','0'],['1','-1']]){
  assert.equal(calc(...pair),null);
}
console.log('OK');
