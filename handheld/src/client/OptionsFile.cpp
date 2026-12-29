#include "OptionsFile.h"
#include <fstream>
#include <stdio.h>
#include <string.h>

OptionsFile::OptionsFile() {
#ifdef __APPLE__
	settingsPath = "./Documents/options.txt";
#elif defined(ANDROID)
	settingsPath = "options.txt";
#else
	settingsPath = "options.txt";
#endif
}

void OptionsFile::save(const StringVector& settings) {
	FILE* pFile = fopen(settingsPath.c_str(), "w");
	if(pFile != NULL) {
		for(StringVector::const_iterator it = settings.begin(); it != settings.end(); ++it) {
			fprintf(pFile, "%s\n", it->c_str());
		}
		fclose(pFile);
	}
}

StringVector OptionsFile::getOptionStrings() {
	StringVector returnVector;
	std::ifstream file(settingsPath.c_str());
	std::string line;
	while (std::getline(file, line)) {
		const std::string::size_type separator = line.find(':');
		if (separator == std::string::npos)
			continue;
		returnVector.push_back(line.substr(0, separator));
		returnVector.push_back(line.substr(separator + 1));
	}
	return returnVector;
}
