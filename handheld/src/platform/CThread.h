/*
 *  CThread.h
 *  Created by aegzorz on 2007-02-09.
 *  Copyright 2007 Oxeye. All rights reserved.
 */

#ifndef _OX_CORE_CTHREAD_H_
#define _OX_CORE_CTHREAD_H_

#ifdef WIN32
	#include <windows.h>
#endif

typedef void *( * pthread_fn )( void * );

#if defined(LINUX) || defined(ANDROID) || defined(__APPLE__) || defined(POSIX)
	#include <pthread.h>
	#include <unistd.h>

#endif
#ifdef MACOSX
	#include <CoreServices/CoreServices.h>
	#include <unistd.h>
#endif

	class CThread
	{
	public:
		CThread( pthread_fn threadFunc, void* threadParam );

		virtual ~CThread();

		bool isStarted() const { return m_started; }
		
		static void sleep( const unsigned int millis );
	
	private:
		bool m_started;
	#ifdef WIN32
		LPTHREAD_START_ROUTINE		mp_threadFunc;
		DWORD						m_threadID;
		HANDLE						m_threadHandle;
	#endif
	#if defined(LINUX) || defined(ANDROID) || defined(__APPLE__) || defined(POSIX)
		pthread_fn					mp_threadFunc;
		pthread_t					m_thread;
	#endif
	#ifdef MACOSX
		TaskProc					mp_threadFunc;
		MPTaskID					m_threadID;
	#endif
	
	};



#endif // _OX_CORE_CTHREAD_H_
