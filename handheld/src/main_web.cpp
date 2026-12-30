#include "NinecraftApp.h"
#include "AppPlatform_web.h"
#include "platform/input/Keyboard.h"
#include "platform/input/Mouse.h"
#include "platform/input/Multitouch.h"
#include "client/renderer/gles.h"
#include <emscripten.h>
#include <emscripten/html5.h>
#include <cmath>

static const char* CANVAS = "#canvas";
static NinecraftApp* g_app = NULL;
static AppPlatform_web* g_platform = NULL;
static int g_canvasWidth = 0;
static int g_canvasHeight = 0;
static long g_touchIds[Multitouch::MAX_POINTERS];

static void resizeCanvas()
{
	double cssWidth = 0;
	double cssHeight = 0;
	if (emscripten_get_element_css_size(CANVAS, &cssWidth, &cssHeight) != EMSCRIPTEN_RESULT_SUCCESS)
		return;
	double ratio = emscripten_get_device_pixel_ratio();
	if (ratio < 1.0) ratio = 1.0;
	if (ratio > 2.0) ratio = 2.0;
	const int width = (int)ceil(cssWidth * ratio);
	const int height = (int)ceil(cssHeight * ratio);
	if (width <= 0 || height <= 0 || (width == g_canvasWidth && height == g_canvasHeight)) return;
	if (emscripten_set_canvas_element_size(CANVAS, width, height) != EMSCRIPTEN_RESULT_SUCCESS) return;
	g_canvasWidth = width;
	g_canvasHeight = height;
	if (g_platform) g_platform->setScreenSize(width, height);
	if (g_app) g_app->setSize(width, height);
	glViewport(0, 0, width, height);
}

static void updateCanvasSize()
{
	resizeCanvas();
}

static int toCanvasX(double x)
{
	double cssWidth = 0, cssHeight = 0;
	if (emscripten_get_element_css_size(CANVAS, &cssWidth, &cssHeight) == EMSCRIPTEN_RESULT_SUCCESS && cssWidth > 0)
		return (int)(x * g_canvasWidth / cssWidth);
	return (int)x;
}

static int toCanvasY(double y)
{
	double cssWidth = 0, cssHeight = 0;
	if (emscripten_get_element_css_size(CANVAS, &cssWidth, &cssHeight) == EMSCRIPTEN_RESULT_SUCCESS && cssHeight > 0)
		return (int)(y * g_canvasHeight / cssHeight);
	return (int)y;
}

static EM_BOOL onMouse(int eventType, const EmscriptenMouseEvent* event, void*)
{
	const short x = (short)toCanvasX(event->canvasX);
	const short y = (short)toCanvasY(event->canvasY);
	if (eventType == EMSCRIPTEN_EVENT_MOUSEDOWN || eventType == EMSCRIPTEN_EVENT_MOUSEUP) {
		const char state = eventType == EMSCRIPTEN_EVENT_MOUSEDOWN ? MouseAction::DATA_DOWN : MouseAction::DATA_UP;
		if (event->button == 0) Mouse::feed(MouseAction::ACTION_LEFT, state, x, y);
		else if (event->button == 2) Mouse::feed(MouseAction::ACTION_RIGHT, state, x, y);
		if (eventType == EMSCRIPTEN_EVENT_MOUSEDOWN && event->button == 0 && g_app && g_app->level && !g_app->screen)
			emscripten_request_pointerlock(CANVAS, EM_TRUE);
	} else if (eventType == EMSCRIPTEN_EVENT_MOUSEMOVE) {
		Mouse::feed(MouseAction::ACTION_MOVE, MouseAction::DATA_UP, x, y,
			(short)event->movementX, (short)event->movementY);
	}
	return EM_TRUE;
}

static int findTouchSlot(long id, bool allocate)
{
	for (int i = 0; i < Multitouch::MAX_POINTERS; ++i)
		if (g_touchIds[i] == id) return i;
	if (!allocate) return -1;
	for (int i = 0; i < Multitouch::MAX_POINTERS; ++i) {
		if (g_touchIds[i] == -1) {
			g_touchIds[i] = id;
			return i;
		}
	}
	return -1;
}

static EM_BOOL onTouch(int eventType, const EmscriptenTouchEvent* event, void*)
{
	const bool down = eventType == EMSCRIPTEN_EVENT_TOUCHSTART;
	const bool up = eventType == EMSCRIPTEN_EVENT_TOUCHEND || eventType == EMSCRIPTEN_EVENT_TOUCHCANCEL;
	for (int i = 0; i < event->numTouches; ++i) {
		const EmscriptenTouchPoint& point = event->touches[i];
		if (!point.isChanged) continue;
		const int slot = findTouchSlot(point.identifier, down);
		if (slot < 0) continue;
		const char action = down || up ? MouseAction::ACTION_LEFT : MouseAction::ACTION_MOVE;
		const char state = down ? MouseAction::DATA_DOWN : MouseAction::DATA_UP;
		Multitouch::feed(action, state, (short)toCanvasX(point.canvasX), (short)toCanvasY(point.canvasY), (char)slot);
		if (up) g_touchIds[slot] = -1;
	}
	return EM_TRUE;
}

static EM_BOOL onKeyboard(int eventType, const EmscriptenKeyboardEvent* event, void*)
{
	const int key = event->keyCode & 0xff;
	if (eventType == EMSCRIPTEN_EVENT_KEYDOWN) {
		if (!event->repeat) Keyboard::feed((unsigned char)key, KeyboardAction::KEYDOWN);
		if (key == Keyboard::KEY_ESCAPE) emscripten_exit_pointerlock();
	} else if (eventType == EMSCRIPTEN_EVENT_KEYUP) {
		Keyboard::feed((unsigned char)key, KeyboardAction::KEYUP);
	} else if (eventType == EMSCRIPTEN_EVENT_KEYPRESS && event->charValue[0]) {
		Keyboard::feedText(event->charValue[0]);
	}
	return EM_TRUE;
}

static void mainLoop()
{
	if (g_app && !g_app->wantToQuit()) {
		g_app->update();
	} else {
		emscripten_cancel_main_loop();
	}
}

static void startApp()
{
	g_platform = new AppPlatform_web();
	g_platform->setScreenSize(g_canvasWidth, g_canvasHeight);
	g_app = new NinecraftApp();
	g_app->externalStoragePath = "/save";
	g_app->externalCacheStoragePath = "/save";
	AppContext context;
	context.platform = g_platform;
	context.doRender = true;
	static_cast<App*>(g_app)->init(context);
	g_app->setSize(g_canvasWidth, g_canvasHeight);
	glViewport(0, 0, g_canvasWidth, g_canvasHeight);

	emscripten_set_resize_callback(EMSCRIPTEN_EVENT_TARGET_WINDOW, NULL, EM_FALSE,
		[](int, const EmscriptenUiEvent*, void*) -> EM_BOOL { updateCanvasSize(); return EM_TRUE; });
	emscripten_set_mousedown_callback(CANVAS, NULL, EM_TRUE, onMouse);
	emscripten_set_mouseup_callback(CANVAS, NULL, EM_TRUE, onMouse);
	emscripten_set_mousemove_callback(CANVAS, NULL, EM_TRUE, onMouse);
	emscripten_set_touchstart_callback(CANVAS, NULL, EM_TRUE, onTouch);
	emscripten_set_touchmove_callback(CANVAS, NULL, EM_TRUE, onTouch);
	emscripten_set_touchend_callback(CANVAS, NULL, EM_TRUE, onTouch);
	emscripten_set_touchcancel_callback(CANVAS, NULL, EM_TRUE, onTouch);
	emscripten_set_keydown_callback(EMSCRIPTEN_EVENT_TARGET_WINDOW, NULL, EM_TRUE, onKeyboard);
	emscripten_set_keyup_callback(EMSCRIPTEN_EVENT_TARGET_WINDOW, NULL, EM_TRUE, onKeyboard);
	emscripten_set_keypress_callback(EMSCRIPTEN_EVENT_TARGET_WINDOW, NULL, EM_TRUE, onKeyboard);
	// This function is entered from the asynchronous IDBFS sync callback, so it
	// must not unwind the JavaScript callback like a main() entry point would.
	emscripten_set_main_loop(mainLoop, 0, EM_FALSE);
}

extern "C" EMSCRIPTEN_KEEPALIVE void startPocketEdition()
{
	startApp();
}

int main()
{
	for (int i = 0; i < Multitouch::MAX_POINTERS; ++i) g_touchIds[i] = -1;
	EmscriptenWebGLContextAttributes attributes;
	emscripten_webgl_init_context_attributes(&attributes);
	attributes.alpha = EM_FALSE;
	attributes.depth = EM_TRUE;
	attributes.antialias = EM_FALSE;
	attributes.majorVersion = 1;
	attributes.enableExtensionsByDefault = EM_TRUE;
	const EMSCRIPTEN_WEBGL_CONTEXT_HANDLE context = emscripten_webgl_create_context(CANVAS, &attributes);
	if (context <= 0 || emscripten_webgl_make_context_current(context) != EMSCRIPTEN_RESULT_SUCCESS) {
		LOGE("Unable to create the browser WebGL context.\n");
		return 1;
	}
	// emscripten_webgl_create_context does not run Browser's context-created callbacks,
	// which the legacy GL emulator uses to initialize its fixed-function state.
	EM_ASM({ Browser.useWebGL = true; GLImmediate.init(); });
	resizeCanvas();
	EM_ASM({
		try { FS.mkdir('/save'); } catch (error) {}
		FS.mount(IDBFS, {}, '/save');
		FS.syncfs(true, function(error) {
			if (error) console.error('Could not restore saved worlds', error);
			Module._startPocketEdition();
		});
		setInterval(function() {
			FS.syncfs(false, function(error) {
				if (error) console.error('Could not save worlds', error);
			});
		}, 5000);
	});
	return 0;
}
