(function(){
  var f=document.getElementById('cform'), m=document.getElementById('cmsg'), b=document.getElementById('cbtn');
  if(!f) return;
  var about=new URLSearchParams(location.search).get('about');
  if(about){
    var ta=f.querySelector('textarea[name="message"]');
    if(ta && !ta.value) ta.value='سعر غير صحيح على صفحة: '+about+'\nاللينك: '+location.origin+'\nالسعر اللي شايفه على المتجر: ';
  }
  f.addEventListener('submit', function(e){
    e.preventDefault();
    b.disabled=true; m.className='cmsg'; m.textContent='بنبعت…';
    var data=new FormData(f);
    fetch(f.action,{method:'POST',body:data,headers:{'Accept':'application/json'}})
      .then(function(r){ return r.json(); })
      .then(function(j){
        if(j && j.success){
          f.reset(); m.className='cmsg ok'; m.textContent='وصلت رسالتك. هنرد عليك على البريد اللي كتبته.';
        } else {
          m.className='cmsg bad'; m.textContent='الرسالة ما اتبعتتش. جرّب تاني بعد شوية.';
        }
        b.disabled=false;
      })
      .catch(function(){
        m.className='cmsg bad'; m.textContent='الرسالة ما اتبعتتش. جرّب تاني بعد شوية.';
        b.disabled=false;
      });
  });
})();
