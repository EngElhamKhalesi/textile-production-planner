/* Three.js scene enhancement. It fails visibly and safely when a CDN is unavailable. */
(function (global) {
  "use strict";

  function setStatus(status, message, isError) {
    if (!status) return;
    status.textContent = message;
    status.style.color = isError ? "#9b2c2c" : "";
  }

  global.TextilePlannerScene = {
    initScene: function (host, status, machineName, machineDetail) {
      if (!host || !status) return;
      if (!global.THREE) {
        setStatus(status, "کتابخانه Three.js از CDN بارگذاری نشد؛ اتصال اینترنت یا آدرس CDN را بررسی کنید.", true);
        host.innerHTML = '<div class="scene-placeholder">نمای سه‌بعدی در دسترس نیست.<br>کتابخانه Three.js بارگذاری نشد.</div>';
        return;
      }
      if (!global.THREE.OrbitControls) {
        setStatus(status, "کنترل‌های Three.js بارگذاری نشد؛ صحنه پایه نمایش داده می‌شود.", true);
      }

      try {
        host.replaceChildren();
        var width = Math.max(host.clientWidth || 640, 320);
        var height = Math.max(host.clientHeight || 420, 400);
        var scene = new THREE.Scene();
        scene.background = new THREE.Color(0xe2ece9);
        // A wider FOV and a deliberate diagonal position keep the 50 x 30 m layout visible on load.
        var camera = new THREE.PerspectiveCamera(52, width / height, 0.1, 240);
        camera.position.set(34, 28, 36);
        var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
        renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, 2));
        renderer.setSize(width, height, false);
        renderer.outputColorSpace = THREE.SRGBColorSpace;
        renderer.domElement.setAttribute("aria-label", "نمای سه‌بعدی شماتیک کارخانه");
        renderer.domElement.style.width = "100%";
        renderer.domElement.style.height = "100%";
        host.appendChild(renderer.domElement);

        scene.add(new THREE.HemisphereLight(0xffffff, 0x526c70, 2.1));
        var key = new THREE.DirectionalLight(0xffffff, 2.2);
        key.position.set(12, 28, 10);
        scene.add(key);
        var floor = new THREE.Mesh(
          new THREE.BoxGeometry(50, 0.25, 30),
          new THREE.MeshStandardMaterial({ color: 0xc5d5d0, roughness: 0.9 })
        );
        floor.position.y = -0.2;
        scene.add(floor);
        var grid = new THREE.GridHelper(50, 10, 0x526c70, 0x8fa7a1);
        grid.position.y = -0.05;
        scene.add(grid);

        var machines = [
          ["بخش آماده‌سازی نخ", -16, 1.5, -8, 8, 3, 4, 0x176b78],
          ["ماشین‌های بافندگی", -3, 1.5, -8, 12, 3, 4, 0x146b68],
          ["رنگرزی و تکمیل", 12, 1.5, -5, 10, 3, 7, 0xa34d36],
          ["کنترل کیفیت و رول‌پیچی", 8, 1.5, 8, 12, 3, 5, 0xd49a3a]
        ];
        var clickable = [];
        machines.forEach(function (m) {
          var mesh = new THREE.Mesh(
            new THREE.BoxGeometry(m[4], m[5], m[6]),
            new THREE.MeshStandardMaterial({ color: m[7], roughness: 0.7 })
          );
          mesh.position.set(m[1], m[2], m[3]);
          mesh.userData = { name: m[0] };
          scene.add(mesh);
          clickable.push(mesh);
        });
        var controls = global.THREE.OrbitControls ? new global.THREE.OrbitControls(camera, renderer.domElement) : null;
        // Always establish a camera direction, even when OrbitControls is unavailable.
        camera.lookAt(0, 0, 0);
        if (controls) {
          controls.target.set(0, 1, 0);
          camera.lookAt(controls.target);
          controls.enableDamping = true;
          controls.maxPolarAngle = Math.PI / 2.05;
          controls.minDistance = 15;
          controls.maxDistance = 90;
        }
        var raycaster = new THREE.Raycaster();
        var pointer = new THREE.Vector2();
        renderer.domElement.addEventListener("pointerdown", function (event) {
          var rect = renderer.domElement.getBoundingClientRect();
          pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
          pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
          raycaster.setFromCamera(pointer, camera);
          var hit = raycaster.intersectObjects(clickable)[0];
          if (hit && hit.object.userData.name) {
            if (machineName) machineName.textContent = hit.object.userData.name;
            if (machineDetail) machineDetail.textContent = "جزء شماتیک انتخاب‌شده در چیدمان کارخانه.";
          }
        });
        function resize() {
          var w = Math.max(host.clientWidth || 640, 320);
          var h = Math.max(host.clientHeight || 420, 400);
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h, false);
        }
        if (global.ResizeObserver) new ResizeObserver(resize).observe(host);
        global.addEventListener("resize", resize);
        function animate() {
          if (controls) controls.update();
          renderer.render(scene, camera);
          global.requestAnimationFrame(animate);
        }
        setStatus(status, "نمای سه‌بعدی آماده است؛ برای چرخش و بزرگ‌نمایی از ماوس استفاده کنید.", false);
        animate();
      } catch (error) {
        console.error("Three.js scene initialization failed", error);
        setStatus(status, "راه‌اندازی نمای سه‌بعدی انجام نشد؛ جزئیات خطا در کنسول مرورگر ثبت شده است.", true);
        host.innerHTML = '<div class="scene-placeholder">نمای سه‌بعدی آماده نشد.<br>کنسول مرورگر را برای جزئیات بررسی کنید.</div>';
      }
    }
  };
}(window));
