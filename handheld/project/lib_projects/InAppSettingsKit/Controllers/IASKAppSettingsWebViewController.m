//
//  IASKAppSettingsWebViewController.m
//  http://www.inappsettingskit.com
//
//  Copyright (c) 2010:
//  Luc Vandal, Edovia Inc., http://www.edovia.com
//  Ortwin Gentz, FutureTap GmbH, http://www.futuretap.com
//  All rights reserved.
//
//  It is appreciated but not required that you give credit to Luc Vandal and Ortwin Gentz,
//  as the original authors of this code. You can give credit in a blog post, a tweet or on
//  a info page of your app. Also, the original authors appreciate letting them know if you use this code.
//
//  This code is licensed under the BSD license that is available at: http://www.opensource.org/licenses/bsd-license.php
//

#import "IASKAppSettingsWebViewController.h"

@implementation IASKAppSettingsWebViewController

@synthesize url;
@synthesize webView;

- (id)initWithFile:(NSString*)urlString key:(NSString*)key {
	if (!(self = [super initWithNibName:nil bundle:nil])) {
		return nil;
	}

	self.url = [NSURL URLWithString:urlString];
	if (!self.url || ![self.url scheme]) {
		NSString *path = [[NSBundle mainBundle] pathForResource:[urlString stringByDeletingPathExtension] ofType:[urlString pathExtension]];
		self.url = path ? [NSURL fileURLWithPath:path] : nil;
	}
	return self;
}

- (void)dealloc {
	[webView release];
	webView = nil;
	[url release];
	url = nil;
	[super dealloc];
}

- (void)viewDidLoad {
	[super viewDidLoad];
	if (!self.webView) {
		self.webView = [[[WKWebView alloc] initWithFrame:self.view.bounds] autorelease];
		self.webView.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
		self.webView.navigationDelegate = self;
		[self.view addSubview:self.webView];
	}
}

- (void)viewWillAppear:(BOOL)animated {
	[super viewWillAppear:animated];
	if (self.url) {
		[self.webView loadRequest:[NSURLRequest requestWithURL:self.url]];
	}
}

- (void)webView:(WKWebView *)webView didFinishNavigation:(WKNavigation *)navigation {
	self.navigationItem.title = webView.title;
}

- (void)webView:(WKWebView *)webView
	decidePolicyForNavigationAction:(WKNavigationAction *)navigationAction
	decisionHandler:(void (^)(WKNavigationActionPolicy))decisionHandler {
	NSURL *newURL = navigationAction.request.URL;
	if (![newURL host] || [[newURL host] isEqualToString:[self.url host]]) {
		decisionHandler(WKNavigationActionPolicyAllow);
		return;
	}

	[[UIApplication sharedApplication] openURL:newURL options:@{} completionHandler:nil];
	decisionHandler(WKNavigationActionPolicyCancel);
}

@end
