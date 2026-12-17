"""The 404 page.

Served by Cloudflare Pages at any unmatched path, so every asset and every link
here is root-absolute: a relative path would resolve against whatever junk URL
the visitor landed on.
"""

HTML = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, follow">
<title>الصفحة دي مش موجودة · رِبح</title>
<meta name="theme-color" content="#F7F6F1">
<link rel="stylesheet" href="/assets/style.css">
<link rel="icon" href="/assets/favicon.svg">
</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="/"><b>رِبح</b><span>سوق مختار</span></a>
  <nav class="countries" aria-label="البلد">
    <a href="/">مصر</a>
    <a href="/ae/">الإمارات</a>
  </nav>
</div></header>
<main>
<div class="wrap"><div class="single" style="text-align:center;padding-top:38px">
<p class="eyebrow">404</p>
<h1>الصفحة دي مش موجودة</h1>
<p class="lead">الرابط اللي فتحته مش على الموقع. ممكن يكون اتغيّر، أو فيه حرف غلط، أو اللينك قديم.</p>
<form class="search404" action="/" method="get" role="search">
  <input type="search" name="q" placeholder="دوّر على منتج…" aria-label="بحث في المنتجات" autocomplete="off">
  <button type="submit">دوّر</button>
</form>
<p class="lead" style="margin-top:20px"><a href="/">ارجع للسوق</a> · <a href="/deals/eg/">أكبر الخصومات</a> · <a href="/best/">أفضل العروض</a></p>
</div></div>
</main>
</body>
</html>
"""
