// Exercita o JS da página com API e DOM simulados. Não substitui teste em navegador.
const {readFileSync}=require('node:fs');
const {runInNewContext}=require('node:vm');
const assert=require('node:assert/strict');
const {webcrypto}=require('node:crypto');
const script=readFileSync(__dirname+'/index.html','utf8').split('<script>')[1].split('</script>')[0];
const records=JSON.parse(readFileSync(0,'utf8'));
async function exercise(record){
  const main={}, controls={};
  const context={
    location:{protocol:'http:',pathname:'/admin'},
    document:{
      querySelector:s=>s==='main'?main:{},
      getElementById:k=>controls[k]??={},
      addEventListener(){}
    },
    window:{addEventListener(){}},scrollTo(){},crypto:webcrypto,
    setTimeout,clearTimeout,record,
    async fetch(path,{body}){
      const payload=JSON.parse(body);
      const values={invite:{key:'apenas-teste'},login:{},view:record,draft:{rev:1}};
      const action=path.split('/').pop();
      if(action==='draft')context.saved=payload;
      return {ok:true,json:async()=>values[action]};
    }
  };
  const run=code=>runInNewContext(code,context);
  run(script);
  await run('simulate(record.kind)');
  assert.match(main.innerHTML,/ETAPA 1 DE/);
  await run('changed();flush()');
  const keys=record.schema.flatMap(([,qs])=>qs.map(([k])=>k));
  assert.ok(Object.keys(context.saved.fields).every(key=>keys.includes(key)));
  for(const [i,[,qs]] of record.schema.entries()){
    run('step='+i+';form()');
    for(const [key,,type,required] of qs){
      assert.ok(main.innerHTML.includes('name="'+key+'"'));
      const v=context.saved.fields[key];
      if(required)assert.ok(v,key);
      if(v&&Array.isArray(type))assert.ok(type.includes(v),key);
    }
  }
  run('step=data.schema.length;form()');
  assert.match(main.innerHTML,/Confirmar e enviar/);
  assert.equal((main.innerHTML.match(/type="checkbox"/g)||[]).length,3);
  assert.doesNotMatch(main.innerHTML,/ checked/);
  const content=run('workspace()');
  assert.match(content,/Notas privadas/);
  assert.match(content,/Últimos 30 minutos/);
  if(record.kind==='full'){
    for(const txt of ['73,6 h','R$ 2.576','1,9/5','não avaliada','ESTIMATIVA'])assert.ok(content.includes(txt),txt);
  }else{
    assert.doesNotMatch(content,/Maturidade autodeclarada|R\$ 2.576/);
  }
  return context.saved.fields;
}
Promise.all(records.map(exercise)).then(rows=>console.log(JSON.stringify(rows))).catch(err=>{console.error(err);process.exitCode=1});
