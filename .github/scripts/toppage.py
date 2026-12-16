"""Private reading page: outbound clicks per product and the views behind them.

Not linked from anywhere on the site, noindex, absent from the sitemap.
"""

HTML = '''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>الضغطات · رِبح</title>
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<main class="wrap"><div class="single">
<h1>الضغطات</h1>
<p class="lead" id="sum">بنجيب الأرقام…</p>
<div id="rows"></div>
<p class="note">الزوار: عدد مرات فتح صفحة المنتج. الضغطات: عدد مرات الضغط على زرار الشراء. النسبة = الضغطات ÷ الزوار. الصفحة دي مش متعرّفة في أي مكان على الموقع ومش في خريطة الموقع.</p>
</div></main>
<script>
fetch("../api/top").then(function(r){ return r.json(); }).then(function(d){
  var sum=document.getElementById("sum"), rows=document.getElementById("rows");
  if(!d || !d.top){ sum.textContent="مفيش بيانات."; return; }
  var pct = d.views ? (Math.round(d.clicks*1000/d.views)/10) : 0;
  sum.textContent = "الزوار: "+d.views+" · الضغطات: "+d.clicks+" · النسبة: "+pct+"%";
  var h = '<table style="width:100%;border-collapse:collapse;font-size:14px"><tr style="text-align:right;color:#6C736B"><th>#</th><th>المنتج</th><th>زوار</th><th>ضغطات</th><th>النسبة</th></tr>';
  d.top.forEach(function(r,i){
    var p = r[3] ? (Math.round(r[3]*1000/r[2])/10) : 0;
    h += '<tr style="border-top:1px solid #E4E1D6"><td>'+(i+1)+'</td><td><a href="../p/'+r[0]+'/'+r[1]+'/">'+r[1]+'</a></td><td>'+r[2]+'</td><td>'+r[3]+'</td><td>'+p+'%</td></tr>';
  });
  rows.innerHTML = h+'</table>';
}).catch(function(){ document.getElementById("sum").textContent="تعذّر قراءة الأرقام."; });
</script>
</body>
</html>
'''
