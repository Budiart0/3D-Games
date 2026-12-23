from direct.showbase.ShowBase import ShowBase
from panda3d.core import DirectionalLight, AmbientLight
from panda3d.core import TransparencyAttrib, WindowProperties
from panda3d.core import CollisionTraverser, CollisionNode, CollisionBox, CollisionRay, CollisionHandlerQueue
from panda3d.core import TransparencyAttrib, WindowProperties
from direct.gui.OnscreenImage import OnscreenImage

class Game(ShowBase):
    def __init__(self):
        super().__init__()
        self.models = {}
        self.disableMouse()
        self.key_map = {'forward': False, 'backward': False, 'left': False, 'right': False, 'up': False, 'down': False}
        self.mouse_locked = False
        self.block_types = ['grass', 'dirt', 'stone', 'sand']
        self.selected_block = 'grass'
        self.setup_controls()
        self.lock_mouse()
        self.load_model()
        self.generate_world(size=16)
        self.setup_lights()
        self.setup_skybox()
        self.setup_raycast()
        self.setup_crosshair()
        self.taskMgr.add(self.update, 'game_loop')

    def select_block(self, block_type):
        self.selected_block = block_type

    def load_model(self):
        self.models['stone'] = self.loader.loadModel('stone-block.glb')
        self.models['dirt'] = self.loader.loadModel('dirt-block.glb')
        self.models['grass'] = self.loader.loadModel('grass-block.glb')
        self.models['grass'].setHpr(0, 90, 0)
        self.models['sand'] = self.loader.loadModel('sand-block.glb')

    def create_blocks(self, x, y, z, block_type='grass'):
        node = self.render.attachNewNode(f'block_{x}_{y}_{z}')
        node.setPos(x, y, z)
        self.models[block_type].instanceTo(node)

        box = CollisionBox((-1,-1,-1), (1,1,1))
        collider_node = CollisionNode('block_collider')
        collider_node.addSolid(box)
        collider = node.attachNewNode(collider_node)
        collider.setPythonTag('owner', node)

        return node

    def setup_raycast(self):
        self.cTrav = CollisionTraverser()
        self.ray_queue = CollisionHandlerQueue()

        ray = CollisionRay(0, 0, 0, 0, 1, 0)
        ray_node = CollisionNode('camera_ray')
        ray_node.addSolid(ray)
        ray_np = self.camera.attachNewNode(ray_node)

        self.cTrav.addCollider(ray_np, self.ray_queue)

    def generate_world(self, size=16):
        for x in range(-size // 2, size // 2):
            for y in range(-size // 2, size // 2):
                self.create_blocks(x*2, y*2, 0, 'grass')
                self.create_blocks(x*2, y*2, -2, 'dirt')

    def setup_lights(self):
        sun = DirectionalLight('sun')
        sun.setColor((0.8, 0.8, 0.8, 1))
        sun_np = self.render.attachNewNode(sun)
        sun_np.setHpr(30, -60, 0)
        self.render.setLight(sun_np)

        ambient = AmbientLight('ambient')
        ambient.setColor((0.3, 0.3, 0.3, 1))
        self.render.setLight(self.render.attachNewNode(ambient))

    def setup_skybox(self):
        try:
            sky = self.loader.loadModel('skybox/skybox.egg')
            sky.setScale(500)
            sky.setBin('background', 1)
            sky.setDepthWrite(0)
            sky.setLightOff()
            sky.reparentTo(self.render)
        except Exception as e:
            print(f'Skybox dilewati: {e}')

    def set_key(self, action, pressed):
        self.key_map[action] = pressed

    def setup_controls(self):
        keymap = {
            'w' : 'forward', 's': 'backward', 'a': 'left', 'd': 'right',
            'space': 'up', 'lshift': 'down',
        }
        self.accept('1', self.select_block, ['grass'])
        self.accept('2', self.select_block, ['dirt'])
        self.accept('3', self.select_block, ['stone'])
        self.accept('4', self.select_block, ['sand'])

        for key, action in keymap.items():
            self.accept(key, self.set_key, [action, True])
            self.accept(f'{key}-up', self.set_key, [action, False])


        self.accept('escape', self.toggle_mouse)
        self.accept('mouse1', self.destroy_block)
        self.accept('mouse3', self.place_block)

    def lock_mouse(self):
        if hasattr(self.win, 'requestProperties'):
            props = WindowProperties()   
            props.setCursorHidden(True)
            self.win.requestProperties(props)
        self.mouse_locked = True

    def unlock_mouse(self):
        if hasattr(self.win, 'requestProperties'):
            props = WindowProperties()
            props.setCursorHidden(False)
            self.win.requestProperties(props)
        self.mouse_locked = False

    def toggle_mouse(self):
        if self.mouse_locked: self.unlock_mouse()
        else: self.lock_mouse()

    def update(self, task):
        dt = globalClock.getDt()
        speed = 14.0

        if self.key_map['forward']: self.camera.setY(self.camera, speed * dt)
        if self.key_map['backward']: self.camera.setY(self.camera, -speed * dt)
        if self.key_map['left']: self.camera.setX(self.camera, -speed * dt)
        if self.key_map['right']: self.camera.setX(self.camera, speed * dt)
        if self.key_map['up']: self.camera.setZ(self.render, self.camera.getZ() + speed * dt)
        if self.key_map['down']: self.camera.setZ(self.render, self.camera.getZ() - speed * dt)
        if self.mouse_locked and self.mouseWatcherNode and self.mouseWatcherNode.hasMouse():
            pointer = self.win.getPointer(0)
            cx = self.win.getXSize() // 2
            cy = self.win.getYSize() // 2
            dx = pointer.getX() - cx
            dy = pointer.getY() - cy
            sensitivity = 0.15
            self.camera.setH(self.camera.getH() - dx * sensitivity)
            self.camera.setP(self.camera.getP() - dy * sensitivity)
            self.camera.setP(min(85, max(-85, self.camera.getP())))
            self.win.movePointer(0, cx, cy)

        return task.cont if task else None

    def destroy_block(self):
        if self.ray_queue.getNumEntries() > 0:
            self.ray_queue.sortEntries()
            hit = self.ray_queue.getEntry(0)
            block = hit.getIntoNodePath().getPythonTag('owner')

            if block and self.camera.getDistance(block) < 14:
                block.removeNode()
                print('Blok dihancurkan!')

    def place_block(self):
        if self.ray_queue.getNumEntries() > 0:
            self.ray_queue.sortEntries()
            hit = self.ray_queue.getEntry(0)
            block = hit.getIntoNodePath().getPythonTag('owner')

            if block and self.camera.getDistance(block) < 14:
                normal = hit.getSurfaceNormal(self.render)
                new_pos = block.getPos() + normal * 2
                self.create_blocks(new_pos.x, new_pos.y, new_pos.z, self.selected_block)

    def setup_crosshair(self):
        crosshair = OnscreenImage(image='crosshair.png', pos=(0,0,0), scale=0.05)
        crosshair.setTransparency(TransparencyAttrib.MAlpha)

game = Game()
game.run()