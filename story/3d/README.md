# PearStudio Stories 3D

Короткие (35–60 с) законченные 3D low-poly истории, 1080x1920, 30 кадров/с. Старый 2D-сборщик `story/story.py` больше не используется.

| Файл | Что это |
|---|---|
| `script.json` | номер, фразы, музыка и звуки по сценам |
| `sound.py` | озвучка Piper, музыка, звуки; пишет `timeline.json` и `audio.wav` |
| `engine.js` | люди с мимикой, живые тени, дома, деревья, свет, шейдеры, камера |
| `episode.js` | постановка: одна функция на каждую сцену из `script.json` (ключ = `id`) |
| `film.mjs` | кадры для проверки, рендер сцены, склейка |

## Локальная проверка
```
cd story/3d && npm ci && pip install piper-tts numpy scipy --break-system-packages
python3 -m piper.download_voices ru_RU-dmitri-medium
python3 sound.py                          # длина сцен; повторять после правки фраз
AT=0,.4,.8 COLS=6 node film.mjs stills    # все сцены -> stills.jpg, около 2 с на кадр
AT=.1,.3,.5,.7,.9 node film.mjs stills door   # одна сцена подробно
```
Весь ролик локально не рендерить (около часа). Push `script.json`/`*.js` в `media` запускает workflow `story3d`: сцены рендерятся параллельно, готовый файл попадает в ветку `media-out` как `ep<number>.mp4`.

## Сцена
```js
name() {
  const s = new THREE.Scene(), cam = E.camera(38); /* мир, свет, люди */
  return { scene: s, cam, draw(t, dur, line) { /* позы, лица, камера на секунде t */ return { ...DUSK, sun, focus: 5, blur: .4 }; } };
}
```
- `line(n)` = секунда, когда начинается фраза n (с нуля). К ней привязывать действия.
- Всё считается только от `t` (без Math.random и накопления): кадры рисуются на разных машинах.
- Люди: `new Person({top, pants, hair, skin, style: short|long|grey|bald, size, glasses, scarf, seed})`, рост около 1.7, смотрят в +z, пол y=0. `at(x, z, поворот)`.
- Позы `pose.idle/walk/wave/beckon/shiver/reach/dance/sit/kneel/hold`, смешивание `mix(a, b, k)`, поправка `add(a, {...})`, `mirror(p)`. Новая поза = объект углов (список у `J` в engine.js).
- Лица `mood.*`, плавный переход `mixMood(a, b, k)`, `setFace(лицо, t)`: моргание само.
- Живая тень `Shade`: `rise: 0` на земле, `.98` стоит, `diss` рассыпание. Обычные реальные тени есть у всех, пока не вызвать `noCast()`.
- Свет: `sunLight` (тени), `rimLight` (подсветка лица спереди: V(-2,2,5), сила 1.5–2.5, без неё лица тёмные), `ambient`, `lantern()` (тёплый, с тенями).
- Взгляд (возвращает `draw`): `fog, fogD, rays, bloom, ex` (яркость), `sat, focus, blur, fade, tint, capY` (высота субтитров 0–1).
- Камера: `shot(cam, t, [откуда, куда смотрит], [докуда, куда], t / dur)`.

## Что уже ломалось
- Герой должен занимать среднюю полосу: кадр узкий, на расстоянии 4 видно всего ±0.8 по x.
- Субтитры не закрывают лицо: переносить через `capY` (.12–.19 сверху, .715 обычно, не ниже .8: там кнопки TikTok).
- Тёмный предмет перед героем закрывает его: ставить сбоку.
- Ночь делать синей, но светлой; лица должны читаться на телефоне.
