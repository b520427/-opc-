// A minimal Word document that the native WeChat document viewer can open offline.
function utf8(value) {
  const bytes=[];
  for(const ch of value){const n=ch.codePointAt(0);if(n<128)bytes.push(n);else if(n<2048)bytes.push(192|n>>6,128|n&63);else if(n<65536)bytes.push(224|n>>12,128|n>>6&63,128|n&63);else bytes.push(240|n>>18,128|n>>12&63,128|n>>6&63,128|n&63);}
  return bytes;
}
function crc32(bytes){let crc=-1;for(const b of bytes){crc^=b;for(let i=0;i<8;i++)crc=crc>>>1^((crc&1)?0xedb88320:0);}return (crc^-1)>>>0;}
function archive(parts){
  const body=[],directory=[];
  function u16(out,n){out.push(n&255,n>>>8&255);}
  function u32(out,n){u16(out,n);u16(out,n>>>16);}
  function entry(out,data,name,crc){u16(out,20);u16(out,0);u16(out,0);u16(out,0);u16(out,33);u32(out,crc);u32(out,data.length);u32(out,data.length);u16(out,name.length);u16(out,0);}
  for(const [path,text] of parts){const data=utf8(text),name=utf8(path),crc=crc32(data),offset=body.length;u32(body,0x04034b50);entry(body,data,name,crc);body.push(...name);for(const byte of data)body.push(byte);u32(directory,0x02014b50);u16(directory,20);entry(directory,data,name,crc);u16(directory,0);u16(directory,0);u16(directory,0);u32(directory,0);u32(directory,offset);directory.push(...name);}
  const offset=body.length;body.push(...directory);u32(body,0x06054b50);u16(body,0);u16(body,0);u16(body,parts.length);u16(body,parts.length);u32(body,directory.length);u32(body,offset);u16(body,0);return new Uint8Array(body).buffer;
}
function escapeXml(s){return String(s||'待补充').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g,'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
module.exports=function documentFor(work,guidance,feedback){
  const revisions = work.releases?.length ? work.releases.slice(0,2) : [{version:work.version,date:work.date,change:work.change || '首次登记'}];
  const lines = ['见作 · 校内项目卡', work.title, work.short, '创作者　'+work.authorName+' · '+work.college, '作品版本　v'+work.version, '最近版本'];
  for (const release of revisions) lines.push('v'+release.version+' · '+release.date+' · '+release.change);
  lines.push('最近试用反馈');
  if (!feedback.length) lines.push('尚无反馈');
  for (const item of feedback) {
    lines.push('v'+item.version+' · '+item.kind+' · '+item.date, '输入或步骤　'+item.input, '实际结果　'+item.actual, '预期行为　'+(item.expected || '待补充'));
  }
  lines.push('指导意见　'+(guidance.note || '待填写'), '复测日期　'+(guidance.due || '待约定'), '跟进状态　'+guidance.stage, '使用许可　'+work.license, work.author==='me'?'作者已授权校内项目卡':'示例作品与示例授权');
  const paragraphs=lines.map((line,i)=>'<w:p><w:r>'+(i===1?'<w:rPr><w:b/><w:sz w:val="40"/></w:rPr>':'')+'<w:t xml:space="preserve">'+escapeXml(line)+'</w:t></w:r></w:p>').join('');
  return archive([['[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'],['_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="doc" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'],['word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+paragraphs+'<w:sectPr/></w:body></w:document>']]);
};
