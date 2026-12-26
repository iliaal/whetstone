mkdir -p "$1"; cd "$1"
cat > booking.html <<'X'
<!doctype html>
<html>
<head>
<title>Booking</title>
<style>
body { margin: 0; font-family: Arial; color: #333; }
video { position: fixed; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: -1; }
.box { width: 640px; margin: 40px auto; background: #fff; padding: 30px; border-radius: 4px; }
h1 { color: #f7b32b; font-size: 40px; }
input { font-size: 12px; height: 20px; border: 1px solid #ddd; margin: 4px; outline: none; }
input::placeholder { color: #999; }
.name, .tel, .mail { width: 200px; }
.d, .m, .y, .n { width: 60px; }
.bad { border-color: red; }
#error { color: red; }
.go { background: #f7b32b; color: #fff; padding: 4px 10px; display: inline-block; cursor: pointer; font-size: 12px; }
#left { color: red; font-weight: bold; }
</style>
</head>
<body>
<video src="kitchen.mp4" autoplay muted loop></video>
<div class="box">
  <h1>Osteria Quattro Mani</h1>
  <p id="left"></p>
  <div id="error"></div>
  <form id="f" method="post" action="/book">
    <input class="name" name="name" placeholder="Name"><input class="tel" name="tel" placeholder="Phone"><input class="mail" name="mail" placeholder="E-Mail"><br>
    <input class="d" name="d" placeholder="DD"><input class="m" name="m" placeholder="MM"><input class="y" name="y" placeholder="YYYY">
    <input class="n" name="n" placeholder="Guests"><br>
    <div class="go" onclick="send()">BOOK NOW!!!</div>
  </form>
  <p style="font-size:11px;color:#aaa">Tuesday to Sunday, from 18:00. For more than 8 guests please call 555 0134.</p>
</div>
<script>
document.getElementById('left').textContent = 'Only ' + Math.ceil(Math.random() * 3) + ' tables left today!';
function send() {
  var f = document.getElementById('f'), ok = true;
  for (var i of f.querySelectorAll('input')) {
    i.classList.remove('bad');
    if (!i.value) { i.classList.add('bad'); ok = false; }
  }
  if (!ok) {
    document.getElementById('error').textContent = 'Error in the form';
    f.reset();
    return;
  }
  f.submit();
}
</script>
</body>
</html>
X
