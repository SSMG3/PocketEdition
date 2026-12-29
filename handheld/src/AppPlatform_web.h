#ifndef APPPLATFORM_WEB_H__
#define APPPLATFORM_WEB_H__

#include "AppPlatform.h"
#include <emscripten.h>
#include <png.h>
#include <fstream>
#include <sstream>
#include <ctime>

class AppPlatform_web: public AppPlatform
{
public:
	AppPlatform_web()
	: _screenWidth(854), _screenHeight(480), _dialogId(0), _inputStatus(-2)
	{
		_supportsTouchscreen = emscripten_run_script_int("navigator.maxTouchPoints > 0 ? 1 : 0") != 0;
	}

	int getScreenWidth() { return _screenWidth; }
	int getScreenHeight() { return _screenHeight; }
	void setScreenSize(int width, int height) { _screenWidth = width; _screenHeight = height; }
	float getPixelsPerMillimeter() { return 10.0f; }
	bool supportsTouchscreen() { return _supportsTouchscreen; }
	bool isNetworkEnabled(bool onlyWifiAllowed) { return false; }

	TextureData loadTexture(const std::string& filename, bool textureFolder)
	{
		TextureData out;
		const std::string path = textureFolder ? "data/images/" + filename : filename;
		std::ifstream source(path.c_str(), std::ios::binary);
		if (!source) return out;

		png_structp png = png_create_read_struct(PNG_LIBPNG_VER_STRING, NULL, NULL, NULL);
		if (!png) return out;
		png_infop info = png_create_info_struct(png);
		if (!info) {
			png_destroy_read_struct(&png, NULL, NULL);
			return out;
		}
		if (setjmp(png_jmpbuf(png))) {
			png_destroy_read_struct(&png, &info, NULL);
			return TextureData();
		}
		png_set_read_fn(png, &source, readPng);
		png_read_info(png, info);
		out.w = (int)png_get_image_width(png, info);
		out.h = (int)png_get_image_height(png, info);
		const int colorType = png_get_color_type(png, info);
		const int bitDepth = png_get_bit_depth(png, info);
		if (bitDepth == 16) png_set_strip_16(png);
		if (colorType == PNG_COLOR_TYPE_PALETTE) png_set_palette_to_rgb(png);
		if (colorType == PNG_COLOR_TYPE_GRAY && bitDepth < 8) png_set_expand_gray_1_2_4_to_8(png);
		if (png_get_valid(png, info, PNG_INFO_tRNS)) png_set_tRNS_to_alpha(png);
		if (colorType == PNG_COLOR_TYPE_GRAY || colorType == PNG_COLOR_TYPE_GRAY_ALPHA) png_set_gray_to_rgb(png);
		if (!(colorType & PNG_COLOR_MASK_ALPHA) && !png_get_valid(png, info, PNG_INFO_tRNS)) png_set_filler(png, 0xff, PNG_FILLER_AFTER);
		png_read_update_info(png, info);
		png_bytep* rows = new png_bytep[out.h];
		out.data = new unsigned char[(size_t)out.w * out.h * 4];
		out.memoryHandledExternally = false;
		for (int y = 0; y < out.h; ++y) rows[y] = out.data + (size_t)y * out.w * 4;
		png_read_image(png, rows);
		png_read_end(png, NULL);
		delete[] rows;
		png_destroy_read_struct(&png, &info, NULL);
		return out;
	}

	BinaryBlob readAssetFile(const std::string& filename)
	{
		const std::string path = "data/" + filename;
		std::ifstream input(path.c_str(), std::ios::binary | std::ios::ate);
		if (!input) return BinaryBlob();
		const std::streamsize size = input.tellg();
		if (size <= 0) return BinaryBlob();
		input.seekg(0, std::ios::beg);
		unsigned char* bytes = new unsigned char[(size_t)size];
		if (!input.read((char*)bytes, size)) {
			delete[] bytes;
			return BinaryBlob();
		}
		return BinaryBlob(bytes, (unsigned int)size);
	}

	std::string getDateString(int seconds)
	{
		const time_t value = (time_t)seconds;
		struct tm* date = gmtime(&value);
		char text[64];
		if (!date || !strftime(text, sizeof(text), "%Y-%m-%d %H:%M", date)) return std::string();
		return text;
	}

	void showDialog(int dialogId) { _dialogId = dialogId; }
	void createUserInput()
	{
		_input.clear();
		_inputStatus = 0;
		if (_dialogId == 1) {
			std::string name;
			if (prompt("World name", "New World", name)) {
				_input.push_back(name);
				std::string seed;
				if (prompt("Seed (optional)", "", seed)) _input.push_back(seed);
				_inputStatus = 1;
			}
		} else if (_dialogId == 2) {
			std::string message;
			if (prompt("Chat message", "", message)) {
				_input.push_back(message);
				_inputStatus = 1;
			}
		} else if (_dialogId == 4) {
			std::string name;
			if (prompt("World name", "", name)) {
				_input.push_back(name);
				_inputStatus = 1;
			}
		}
	}
	int getUserInputStatus() { return _inputStatus; }
	StringVector getUserInput() { return _input; }

private:
	static void readPng(png_structp png, png_bytep data, png_size_t length)
	{
		((std::istream*)png_get_io_ptr(png))->read((char*)data, length);
	}
	static bool prompt(const char* label, const char* initial, std::string& value)
	{
		char text[512] = {0};
		const int accepted = EM_ASM_INT({
			var answer = window.prompt(UTF8ToString($0), UTF8ToString($1));
			if (answer === null) return 0;
			stringToUTF8(answer, $2, $3);
			return 1;
		}, label, initial, text, (int)sizeof(text));
		if (!accepted) return false;
		value = text;
		return true;
	}

	int _screenWidth;
	int _screenHeight;
	int _dialogId;
	int _inputStatus;
	bool _supportsTouchscreen;
	StringVector _input;
};

#endif /* APPPLATFORM_WEB_H__ */
