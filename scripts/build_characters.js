const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ENGINE_DIR = 'C:\\Users\\lutfi\\Downloads\\122';
const OUT_DIR = path.resolve(__dirname, '..', 'characters');
const PRESET_DIR = path.join(OUT_DIR, 'presets');

const sandbox = { console, Math, JSON, Object, Array, Number, String, Boolean, RegExp, Error, Date };
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
const ctx = vm.createContext(sandbox);

for (const f of ['character-engine.js', 'python-engine-core.js', 'python-exporter.js']) {
  const code = fs.readFileSync(path.join(ENGINE_DIR, f), 'utf8');
  vm.runInContext(code, ctx, { filename: f });
}

const { DEFAULT_CONFIG } = sandbox.CharacterEngine;
const { generatePythonComponent } = sandbox.PythonExporter;

const EXTRA_METHODS = {
  RakaCharacter: `
    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX, rot3D
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        sh_dx = 110.0 * math.sin(pose.torsoLeanZ)
        sh_dy = 110.0 * (1.0 - math.cos(pose.torsoLeanZ))

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)

        # 1) Glowing cyan holographic smartwatch on left wrist (360-tracked IK)
        p_elb = rot3D(pose.laElb.x, pose.laElb.y, pose.laElb.z, s, c)
        p_hnd = rot3D(pose.laHnd.x, pose.laHnd.y, pose.laHnd.z, s, c)
        p_elb.x += sh_dx * 0.65; p_elb.y += sh_dy * 0.65
        p_hnd.x += sh_dx * 0.35; p_hnd.y += sh_dy * 0.35
        wx = p_elb.x + (p_hnd.x - p_elb.x) * 0.78
        wy = p_elb.y + (p_hnd.y - p_elb.y) * 0.78
        ang = math.atan2(p_hnd.y - p_elb.y, p_hnd.x - p_elb.x)
        ctx.save()
        ctx.translate(wx, wy)
        ctx.rotate(ang)
        ctx.fillStyle = "#1E2430"; ctx.strokeStyle = "#14101A"; ctx.lineWidth = 1.6
        ctx.beginPath(); ctx.roundRect(-4.5, -5.8, 9.0, 11.6, 2.5); ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#22E8FF"
        ctx.beginPath(); ctx.roundRect(-2.4, -3.6, 4.8, 7.2, 1.4); ctx.fill()
        hg = ctx.createRadialGradient(0, -1, 0.5, 0, -1, 9.5)
        hg.addColorStop(0, "rgba(70, 245, 255, 0.55)")
        hg.addColorStop(1, "rgba(34, 199, 229, 0.0)")
        ctx.fillStyle = hg
        ctx.beginPath(); ctx.arc(0, -1, 9.5, 0, math.pi * 2); ctx.fill()
        ctx.restore()

        # 2) World-flag travel patches centered on backpack pocket (rear view)
        if c < -0.15:
            bx = OX - s * 46.0
            scx = max(0.32, abs(c) * 0.75 + 0.3)
            ctx.save()
            ctx.translate(bx, 250.0 + pose.pelvisY)
            ctx.scale(scx, 1.0)
            for px, py, c1, c2 in [(-15, 14, "#E63946", "#FFFFFF"), (4, 14, "#1D4ED8", "#FACC15"), (-5.5, 22, "#16A34A", "#F97316")]:
                ctx.fillStyle = c1; ctx.strokeStyle = "#1E1520"; ctx.lineWidth = 1.1
                ctx.beginPath(); ctx.roundRect(px, py, 11, 6.5, 1.2); ctx.fill(); ctx.stroke()
                ctx.fillStyle = c2; ctx.fillRect(px + 0.8, py + 3.2, 9.4, 2.6)
            ctx.restore()

        ctx.restore()
        return ctx, pose
`,

  NukaCharacter: `
    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        hide_hat = bool(kwargs.get("hide_hat", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        c = math.cos(rad)
        if hide_hat or c <= -0.25:
            return ctx, pose

        neck_dx = 118.0 * math.sin(pose.torsoLeanZ)
        neck_dy = 118.0 * (1.0 - math.cos(pose.torsoLeanZ))
        rel_hb = max(0.0, min(4.5, pose.headBobY - pose.pelvisY))

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)
        ctx.translate(OX + neck_dx, 200.0 + pose.pelvisY + neck_dy + rel_hb)
        ctx.rotate(pose.headTilt)
        ctx.translate(-104.0, -200.0)

        # Seamless fluffy natural arctic fur ruff framing parka hood opening
        ctx.globalAlpha = min(1.0, (c + 0.25) * 2.2)
        puffs = [
            (46, 166, 9.2), (41, 150, 10.2), (41, 132, 10.8), (47, 114, 11.2),
            (59, 98, 11.5), (76, 88, 11.8), (95, 83, 12.0), (113, 83, 12.0),
            (132, 88, 11.8), (149, 98, 11.5), (161, 114, 11.2), (167, 132, 10.8),
            (167, 150, 10.2), (162, 166, 9.2),
        ]
        # Pass 1: unified ink outer silhouette
        ctx.fillStyle = "#1E1620"
        for fx, fy, fr in puffs:
            ctx.beginPath(); ctx.arc(fx, fy, fr + 2.5, 0, math.pi * 2); ctx.fill()
        # Pass 2: shaded fur base cloud (seamless merged volume)
        ctx.fillStyle = "#CDB89B"
        for fx, fy, fr in puffs:
            ctx.beginPath(); ctx.arc(fx, fy, fr, 0, math.pi * 2); ctx.fill()
        # Pass 3: warm sunlit creamy fur loft highlights
        for fx, fy, fr in puffs:
            fg = ctx.createRadialGradient(fx + 2.5, fy - 2.5, 1.0, fx + 1.0, fy - 1.0, fr * 0.92)
            fg.addColorStop(0, "#FDF8EE")
            fg.addColorStop(0.68, "#EFE2CC")
            fg.addColorStop(1, "rgba(205, 184, 155, 0.0)")
            ctx.fillStyle = fg
            ctx.beginPath(); ctx.arc(fx + 1.0, fy - 1.0, fr * 0.92, 0, math.pi * 2); ctx.fill()
        # Pass 4: delicate fur tuft wisps
        ctx.strokeStyle = "rgba(120, 96, 70, 0.42)"; ctx.lineWidth = 1.25; ctx.lineCap = "round"
        for fx, fy, fr in puffs[::2]:
            ang = math.atan2(fy - 140.0, fx - 104.0)
            ctx.beginPath()
            ctx.moveTo(fx - math.cos(ang) * 2.5, fy - math.sin(ang) * 2.5)
            ctx.lineTo(fx + math.cos(ang) * (fr * 0.55), fy + math.sin(ang) * (fr * 0.55))
            ctx.stroke()
        ctx.restore()
        return ctx, pose
`,

  JackCharacter: `
    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        if c <= 0.12:
            return ctx, pose

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)
        ctx.translate(OX, 323.0 + pose.pelvisY)
        ctx.rotate(pose.torsoLeanZ)
        ctx.translate(-104.0, -323.0)
        ctx.translate(104.0 + 46.0 * s, 0.0)
        ctx.scale(max(0.12, c), 1.0)
        ctx.translate(-104.0, 0.0)

        # Dusty barista canvas apron neatly below belt + neon blue-green opal & pocket magnifier!
        ap_g = ctx.createLinearGradient(76, 282, 132, 324)
        ap_g.addColorStop(0, "#D8C8AE")
        ap_g.addColorStop(0.55, "#BEA888")
        ap_g.addColorStop(1, "#8C7456")
        ctx.fillStyle = ap_g; ctx.strokeStyle = "#1F161E"; ctx.lineWidth = 2.0
        ctx.beginPath(); ctx.roundRect(76, 282, 56, 40, [3, 3, 10, 10]); ctx.fill(); ctx.stroke()
        ctx.strokeStyle = "rgba(80, 56, 36, 0.45)"; ctx.lineWidth = 1.2
        ctx.strokeRect(86, 293, 36, 18)
        # Neon blue-green opal sample + brass pocket loupe
        ctx.fillStyle = "#2CEAD0"; ctx.strokeStyle = "#1A141E"; ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.moveTo(95, 293); ctx.lineTo(100, 284); ctx.lineTo(106, 287); ctx.lineTo(103, 293); ctx.closePath()
        ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#C4FFF5"
        ctx.beginPath(); ctx.arc(100, 288, 1.5, 0, math.pi * 2); ctx.fill()
        ctx.fillStyle = "#D8A444"; ctx.strokeStyle = "#1A141E"; ctx.lineWidth = 1.5
        ctx.beginPath(); ctx.arc(114, 289, 4.0, 0, math.pi * 2); ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#E8F8FF"
        ctx.beginPath(); ctx.arc(114, 289, 2.2, 0, math.pi * 2); ctx.fill()
        ctx.restore()
        return ctx, pose
`,

  TashiCharacter: `
    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX, rot3D
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        sh_dx = 110.0 * math.sin(pose.torsoLeanZ)
        sh_dy = 110.0 * (1.0 - math.cos(pose.torsoLeanZ))

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)

        # 1) Crisp white diagonal Bhutanese traffic-police cross-sash + silver shoulder whistle
        if c > 0.14:
            ctx.save()
            ctx.globalAlpha = min(1.0, (c - 0.14) * 3.0)
            ctx.translate(OX, 323.0 + pose.pelvisY)
            ctx.rotate(pose.torsoLeanZ)
            ctx.translate(-104.0, -323.0)
            ctx.translate(104.0 + 48.0 * s, 0.0)
            ctx.scale(max(0.14, c), 1.0)
            ctx.translate(-104.0, 0.0)
            ctx.fillStyle = "#F9FBFF"; ctx.strokeStyle = "#1E1620"; ctx.lineWidth = 2.0
            ctx.beginPath()
            ctx.moveTo(78, 206); ctx.lineTo(88, 204); ctx.lineTo(130, 263); ctx.lineTo(120, 264); ctx.closePath()
            ctx.fill(); ctx.stroke()
            ctx.fillStyle = "#E6EFF8"; ctx.strokeStyle = "#1E1620"; ctx.lineWidth = 1.5
            ctx.beginPath(); ctx.ellipse(118, 230, 4.6, 2.9, 0.4, 0, math.pi * 2); ctx.fill(); ctx.stroke()
            ctx.restore()

        # 2) Signature crisp WHITE CONDUCTOR GLOVES tracked 100% to both 2-Bone IK hands!
        for elb_pt, hnd_pt in ((pose.laElb, pose.laHnd), (pose.raElb, pose.raHnd)):
            pe = rot3D(elb_pt.x, elb_pt.y, elb_pt.z, s, c)
            ph = rot3D(hnd_pt.x, hnd_pt.y, hnd_pt.z, s, c)
            pe.x += sh_dx * 0.65; pe.y += sh_dy * 0.65
            ph.x += sh_dx * 0.35; ph.y += sh_dy * 0.35
            ang = math.atan2(ph.y - pe.y, ph.x - pe.x)
            ctx.save()
            ctx.translate(ph.x, ph.y)
            ctx.rotate(ang)
            ctx.fillStyle = "#EAF1F8"; ctx.strokeStyle = "#1D1520"; ctx.lineWidth = 2.0
            ctx.beginPath()
            ctx.moveTo(-12.5, -5.2); ctx.lineTo(-2.5, -4.4); ctx.lineTo(-2.5, 4.4); ctx.lineTo(-12.5, 5.2); ctx.closePath()
            ctx.fill(); ctx.stroke()
            gg = ctx.createRadialGradient(2.0, -2.0, 1.0, 0.0, 0.0, 8.5)
            gg.addColorStop(0, "#FFFFFF"); gg.addColorStop(0.7, "#F2F6FA"); gg.addColorStop(1, "#CBD6E4")
            ctx.fillStyle = gg
            ctx.beginPath(); ctx.ellipse(1.5, 0.0, 7.2, 6.2, 0.0, 0, math.pi * 2); ctx.fill(); ctx.stroke()
            ctx.beginPath(); ctx.ellipse(-1.2, -5.4, 3.2, 2.2, -0.5, 0, math.pi * 2); ctx.fill(); ctx.stroke()
            ctx.restore()

        ctx.restore()
        return ctx, pose
`,

  AnoukCharacter: `
    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX, rot3D
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        neck_dx = 118.0 * math.sin(pose.torsoLeanZ)
        neck_dy = 118.0 * (1.0 - math.cos(pose.torsoLeanZ))
        rel_hb = max(0.0, min(4.5, pose.headBobY - pose.pelvisY))
        sway = (pose.braidSway or 0.0) * 0.55 + (pose.capeSway or 0.0) * 0.45

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)

        # 1) Soft strawberry-blonde face-framing bangs swoop on front/3-4 view
        if c > -0.15:
            ctx.save()
            ctx.globalAlpha = min(1.0, (c + 0.15) * 2.0)
            ctx.translate(OX + neck_dx, 200.0 + pose.pelvisY + neck_dy + rel_hb)
            ctx.rotate(pose.headTilt)
            ctx.translate(-104.0, -200.0)
            fg = ctx.createLinearGradient(36, 95, 174, 155)
            fg.addColorStop(0, "#B46431"); fg.addColorStop(0.55, "#E39054"); fg.addColorStop(1, "#F4BA86")
            ctx.fillStyle = fg; ctx.strokeStyle = "#1D141E"; ctx.lineWidth = 2.6; ctx.lineJoin = "round"
            # Left soft temple lock
            ctx.beginPath()
            ctx.moveTo(43, 108); ctx.quadraticCurveTo(34, 128, 39, 148); ctx.quadraticCurveTo(47, 134, 52, 114); ctx.closePath()
            ctx.fill(); ctx.stroke()
            # Right soft temple lock flowing smoothly into side braid
            ctx.beginPath()
            ctx.moveTo(165, 108); ctx.quadraticCurveTo(175, 130, 169, 154); ctx.quadraticCurveTo(161, 136, 156, 114); ctx.closePath()
            ctx.fill(); ctx.stroke()
            ctx.restore()

        # 2) Unified sculpted 360-tracked strawberry-blonde SIDE BRAID with chevron plait weave!
        b_top = rot3D(58.0, 176.0 + pose.pelvisY, -4.0, s, c)
        b_top.x += neck_dx; b_top.y += neck_dy + rel_hb
        pts = []
        for i in range(7):
            u = i / 6.0
            bx = b_top.x + u * (14.0 + sway * 0.55) + math.sin(u * 2.6) * 2.5
            by = b_top.y + u * 84.0
            pts.append((bx, by, 8.6 - u * 3.0))

        # Unified dark ink silhouette pass (no separated bead gaps!)
        ctx.fillStyle = "#1D141E"
        for bx, by, br in pts:
            ctx.beginPath(); ctx.ellipse(bx, by, br + 2.3, br * 1.15 + 2.1, 0.12, 0, math.pi * 2); ctx.fill()
        # Seamless shaded strawberry-blonde braid body
        for i, (bx, by, br) in enumerate(pts):
            bg = ctx.createRadialGradient(bx + 2.0, by - 2.0, 0.8, bx, by, br * 1.1)
            bg.addColorStop(0, "#F9C896"); bg.addColorStop(0.55, "#E08B52"); bg.addColorStop(1, "#A8592A")
            ctx.fillStyle = bg
            ctx.beginPath(); ctx.ellipse(bx, by, br, br * 1.1, 0.12, 0, math.pi * 2); ctx.fill()
        # Crisp diagonal woven chevron plait creases
        ctx.strokeStyle = "rgba(92, 42, 16, 0.62)"; ctx.lineWidth = 1.6; ctx.lineCap = "round"
        for i in range(len(pts) - 1):
            bx, by, br = pts[i]
            ctx.beginPath()
            if i % 2 == 0:
                ctx.moveTo(bx - br * 0.72, by - 2.0); ctx.lineTo(bx + br * 0.65, by + 5.5)
            else:
                ctx.moveTo(bx + br * 0.72, by - 2.0); ctx.lineTo(bx - br * 0.65, by + 5.5)
            ctx.stroke()

        # Dutch navy hair tie + tapered blonde braid tassel tip
        tx, ty, _ = pts[-1]
        ctx.fillStyle = "#E08B52"; ctx.strokeStyle = "#1D141E"; ctx.lineWidth = 2.0
        ctx.beginPath()
        ctx.moveTo(tx - 3.5, ty + 4); ctx.quadraticCurveTo(tx + 2 + sway * 0.2, ty + 19, tx + 6 + sway * 0.25, ty + 23)
        ctx.quadraticCurveTo(tx + 9, ty + 13, tx + 4.5, ty + 4); ctx.closePath()
        ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#1E3356"; ctx.strokeStyle = "#1D141E"; ctx.lineWidth = 1.8
        ctx.beginPath(); ctx.roundRect(tx - 6.0, ty + 1.5, 12.0, 5.2, 2.4); ctx.fill(); ctx.stroke()

        ctx.restore()
        return ctx, pose
`,

  HarukaCharacter: `
    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        if c <= 0.12:
            return ctx, pose

        # Traditional Japanese indigo Maekake apron lower panel neatly beneath obi bow
        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)
        ctx.translate(OX, 323.0 + pose.pelvisY)
        ctx.rotate(pose.torsoLeanZ)
        ctx.translate(-104.0, -323.0)
        ctx.translate(104.0 + 46.0 * s, 0.0)
        ctx.scale(max(0.12, c), 1.0)
        ctx.translate(-104.0, 0.0)

        ap_g = ctx.createLinearGradient(74, 282, 136, 324)
        ap_g.addColorStop(0, "#314E82"); ap_g.addColorStop(0.55, "#233963"); ap_g.addColorStop(1, "#172644")
        ctx.fillStyle = ap_g; ctx.strokeStyle = "#1D1520"; ctx.lineWidth = 2.0
        ctx.beginPath(); ctx.roundRect(75, 282, 58, 41, [2, 2, 12, 12]); ctx.fill(); ctx.stroke()
        ctx.strokeStyle = "rgba(245, 238, 224, 0.72)"; ctx.lineWidth = 1.6
        ctx.beginPath(); ctx.moveTo(85, 312); ctx.lineTo(123, 312); ctx.stroke()
        ctx.beginPath(); ctx.arc(104, 299, 5.8, 0, math.pi * 2); ctx.stroke()
        ctx.restore()
        return ctx, pose
`,
};

const CAST = [
  {
    className: 'RakaCharacter',
    fileKey: 'raka',
    config: {
      ...DEFAULT_CONFIG,
      name: 'Raka (Host Penjelajah)',
      prompt: 'Raka penjelajah 23 tahun super energik, rambut hitam pendek berantakan dengan jambul dinamis, jaket windbreaker modular kuning kunyit #F4B41A aksen abu-abu tua, celana kargo gelap, ransel kecil berpatch bendera dunia, jam pintar hologram',
      headShape: 'chubby_oval',
      ears: true,
      earPencil: false,
      skinColor: '#F2C6A0',
      blushColor: '#DC997E',
      irisColor: '#5B371C',
      eyes: 'honey_oval',
      eyebrows: 'thick_arch',
      nose: 'upturned_tiny',
      mouth: 'happy_open',
      beard: 'none',
      faceAccessory: 'none',
      sweatDrop: false,
      blush: false,
      angerVein: false,
      eyeGazeX: 0.08,
      eyeGazeY: -0.02,
      hat: 'none',
      hatPrimary: '#343942',
      hatAccent: '#22C7E5',
      hatTilt: 0,
      hatLiftY: 0,
      backHair: 'windswept_bolt',
      hairColor: '#1B171E',
      outfit: 'cyber_jacket',
      robeColor: '#F4B41A',
      innerColor: '#22C7E5',
      sashColor: '#343942',
      trimColor: '#343942',
      beltStyle: 'utility_belt',
      cape: 'backpack',
      capeColor: '#3A414E',
      emblem: 'none',
      pose: 'point',
      prop: 'none',
      limbColor: '#262A33',
      groundShadow: true,
      customLayers: [],
    },
  },
  {
    className: 'NukaCharacter',
    fileKey: 'nuka',
    config: {
      ...DEFAULT_CONFIG,
      name: 'Nuka (Pemandu Inupiat)',
      prompt: 'Nuka nelayan dan pemandu muda Inupiat 26 tahun Alaska, bahu tegap bulat pakaian musim dingin tebal, wajah ramah pipi frost blush, parka biru tua arktik #1F3A5F dengan trim bulu tebal alami di tudung, sarung tangan kulit tebal, sepatu bot salju tinggi',
      headShape: 'wide',
      ears: false,
      earPencil: false,
      skinColor: '#E9BC96',
      blushColor: '#E68484',
      irisColor: '#332219',
      eyes: 'honey_oval',
      eyebrows: 'happy',
      nose: 'upturned_tiny',
      mouth: 'smirk',
      beard: 'none',
      faceAccessory: 'none',
      sweatDrop: false,
      blush: true,
      angerVein: false,
      eyeGazeX: -0.05,
      eyeGazeY: 0.0,
      hat: 'hood',
      hatPrimary: '#1F3A5F',
      hatAccent: '#F2E6D2',
      hatTilt: 0,
      hatLiftY: 0,
      backHair: 'short',
      hairColor: '#19161D',
      outfit: 'hoodie',
      robeColor: '#1F3A5F',
      innerColor: '#CFE0EE',
      sashColor: '#5B3A24',
      trimColor: '#F2E6D2',
      beltStyle: 'buckle',
      cape: 'none',
      capeColor: '#1F3A5F',
      emblem: 'none',
      pose: 'wave',
      prop: 'none',
      limbColor: '#4B2E1E',
      groundShadow: true,
      customLayers: [],
    },
  },
  {
    className: 'JackCharacter',
    fileKey: 'jack',
    config: {
      ...DEFAULT_CONFIG,
      name: 'Jack (Penambang & Barista Opal)',
      prompt: 'Jack penambang opal dan barista gua 42 tahun Australia, postur sedikit gempal santai, kulit kecokelatan terpanggang matahari gurun, kumis tebal melengkung ramah, senyum lebar, kemeja flanel kotak-kotak terakota #A84A28, celemek kanvas barista berdebu, topi koboi slouch hat',
      headShape: 'pear',
      ears: true,
      earPencil: false,
      skinColor: '#DA9F70',
      blushColor: '#C27E5A',
      irisColor: '#557E8F',
      eyes: 'honey_oval',
      eyebrows: 'thick_arch',
      nose: 'upturned_tiny',
      mouth: 'happy_open',
      beard: 'handlebar',
      faceAccessory: 'none',
      sweatDrop: false,
      blush: false,
      angerVein: false,
      eyeGazeX: 0.04,
      eyeGazeY: 0.0,
      hat: 'cowboy',
      hatPrimary: '#6D4B30',
      hatAccent: '#3D2719',
      hatTilt: -4,
      hatLiftY: 0,
      backHair: 'side_part',
      hairColor: '#4E3420',
      outfit: 'plaid_suspenders',
      robeColor: '#A84A28',
      innerColor: '#C9B79C',
      sashColor: '#4C2E1B',
      trimColor: '#3FE2C2',
      beltStyle: 'buckle',
      cape: 'none',
      capeColor: '#6D4B30',
      emblem: 'none',
      pose: 'akimbo',
      prop: 'none',
      limbColor: '#452C1D',
      groundShadow: true,
      customLayers: [],
    },
  },
  {
    className: 'TashiCharacter',
    fileKey: 'tashi',
    config: {
      ...DEFAULT_CONFIG,
      name: 'Tashi (Polisi Lalu Lintas Bhutan)',
      prompt: 'Tashi polisi lalu lintas Thimphu 34 tahun Bhutan, tegap simetris gestur anggun konduktor, seragam biru langit cerah #5DA9E9 celana biru dongker, selempang putih menyilang, topi pet berlogo emas, sarung tangan putih bersih, peluit perak di bahu',
      headShape: 'tall',
      ears: true,
      earPencil: false,
      skinColor: '#EBBE98',
      blushColor: '#D69480',
      irisColor: '#2D211B',
      eyes: 'honey_oval',
      eyebrows: 'thick_arch',
      nose: 'upturned_tiny',
      mouth: 'smirk',
      beard: 'none',
      faceAccessory: 'none',
      sweatDrop: false,
      blush: false,
      angerVein: false,
      eyeGazeX: 0.0,
      eyeGazeY: 0.0,
      hat: 'cap',
      hatPrimary: '#1D3456',
      hatAccent: '#E8B84B',
      hatTilt: 0,
      hatLiftY: 0,
      backHair: 'short',
      hairColor: '#19161D',
      outfit: 'royal_uniform',
      robeColor: '#5DA9E9',
      innerColor: '#FFFFFF',
      sashColor: '#FFFFFF',
      trimColor: '#F2C84B',
      beltStyle: 'buckle',
      cape: 'none',
      capeColor: '#1D3456',
      emblem: 'none',
      pose: 'heroic',
      prop: 'none',
      limbColor: '#1B2B4B',
      groundShadow: true,
      customLayers: [],
    },
  },
  {
    className: 'AnoukCharacter',
    fileKey: 'anouk',
    config: {
      ...DEFAULT_CONFIG,
      name: 'Anouk (Tukang Pos Kanal)',
      prompt: 'Anouk tukang pos kanal 29 tahun Belanda, tinggi lincah, rambut pirang stroberi dikepang satu ke samping yang berkibar, jaket anti-angin oranye cerah khas pos Belanda #FF6B00, celana chino biru tua, syal rajut krem, sepatu loafers anti-slip',
      headShape: 'tall',
      ears: true,
      earPencil: false,
      skinColor: '#FCE6D6',
      blushColor: '#F0ACA0',
      irisColor: '#3B89BA',
      eyes: 'honey_oval',
      eyebrows: 'happy',
      nose: 'upturned_tiny',
      mouth: 'smirk',
      beard: 'none',
      faceAccessory: 'none',
      sweatDrop: false,
      blush: true,
      angerVein: false,
      eyeGazeX: 0.05,
      eyeGazeY: -0.02,
      hat: 'none',
      hatPrimary: '#E08B52',
      hatAccent: '#FF6B00',
      hatTilt: 0,
      hatLiftY: 0,
      backHair: 'side_part',
      hairColor: '#E08B52',
      outfit: 'safari_explorer',
      robeColor: '#FF6B00',
      innerColor: '#F5E8CF',
      sashColor: '#1E3356',
      trimColor: '#F5E8CF',
      beltStyle: 'buckle',
      cape: 'scarf',
      capeColor: '#F3E5CA',
      emblem: 'none',
      pose: 'wave',
      prop: 'none',
      limbColor: '#1E3150',
      groundShadow: true,
      customLayers: [],
    },
  },
  {
    className: 'HarukaCharacter',
    fileKey: 'haruka',
    config: {
      ...DEFAULT_CONFIG,
      name: 'Haruka (Penjual Kerupuk Rusa)',
      prompt: 'Haruka penjual kerupuk rusa 65 tahun Jepang, tubuh mungil ramah, garis tawa lembut, rambut abu-abu disanggul rapi dengan jepit kayu, rompi kain katun tenun hijau lumut #4F6D52 di atas blus krem, celemek tradisional maekake biru indigo dengan sabuk kain',
      headShape: 'round',
      ears: true,
      earPencil: false,
      skinColor: '#F5DEC8',
      blushColor: '#E5A199',
      irisColor: '#312520',
      eyes: 'happy',
      eyebrows: 'happy',
      nose: 'upturned_tiny',
      mouth: 'smirk',
      beard: 'none',
      faceAccessory: 'none',
      sweatDrop: false,
      blush: true,
      angerVein: false,
      eyeGazeX: 0.0,
      eyeGazeY: 0.0,
      hat: 'none',
      hatPrimary: '#B4B9C4',
      hatAccent: '#8C5A32',
      hatTilt: 0,
      hatLiftY: 0,
      backHair: 'short',
      hairColor: '#B4B9C4',
      outfit: 'hanbok_kimono',
      robeColor: '#4F6D52',
      innerColor: '#F3E8D2',
      sashColor: '#253B66',
      trimColor: '#253B66',
      beltStyle: 'bow',
      cape: 'none',
      capeColor: '#253B66',
      emblem: 'none',
      pose: 'ready',
      prop: 'none',
      limbColor: '#3A343A',
      groundShadow: true,
      customLayers: [
        { layer: 'hat', type: 'line', x: 76, y: 74, x2: 132, y2: 64, stroke: '#1E1520', lineWidth: 6.2 },
        { layer: 'hat', type: 'line', x: 76, y: 74, x2: 132, y2: 64, stroke: '#9B6236', lineWidth: 3.0 },
        { layer: 'hat', type: 'circle', x: 133, y: 63.5, r: 4.4, fill: '#B87B49', stroke: '#1E1520', lineWidth: 2.0 },
        { layer: 'hat', type: 'ellipse', x: 104, y: 70, rx: 19, ry: 13, fill: '#B4B9C4', stroke: '#1B131C', lineWidth: 3.2 },
        { layer: 'hat', type: 'ellipse', x: 109, y: 66, rx: 10, ry: 5, fill: '#DCE0E8', opacity: 0.65 },
      ],
    },
  },
];

fs.mkdirSync(OUT_DIR, { recursive: true });
fs.mkdirSync(PRESET_DIR, { recursive: true });

for (const item of CAST) {
  const res = generatePythonComponent(item.config, {
    className: item.className,
    mode: 'shared',
    defaultAnimation: 'free',
    defaultAngle: 0,
    fps: 30,
    resolutionScale: 3,
    includeDemoScene: true,
    includeComments: true,
  });

  let finalCode = res.code;
  const extra = EXTRA_METHODS[item.className];
  if (extra) {
    const marker = '\n\ndef render_demo_scene(';
    const idx = finalCode.indexOf(marker);
    if (idx !== -1) {
      finalCode = finalCode.slice(0, idx) + extra + finalCode.slice(idx);
    }
  }

  const pyPath = path.join(OUT_DIR, res.fileName);
  fs.writeFileSync(pyPath, finalCode, 'utf8');

  const jsonPath = path.join(PRESET_DIR, `${item.fileKey}.json`);
  fs.writeFileSync(jsonPath, JSON.stringify(item.config, null, 2), 'utf8');

  console.log(`Exported ${res.fileName} (${finalCode.split('\n').length} lines, ${(finalCode.length / 1024).toFixed(1)} KB) + presets/${item.fileKey}.json`);
}
