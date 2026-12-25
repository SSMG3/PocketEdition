package com.mojang.minecraftpe.old;

import android.content.Intent;
import android.net.Uri;
import com.mojang.minecraftpe.old.MainActivity;

public class Minecraft_Market extends MainActivity {
	@Override
	public void buyGame() {
		final Uri buyLink = Uri.parse("market://details?id=com.mojang.minecraftpe.old");
        Intent marketIntent = new Intent( Intent.ACTION_VIEW, buyLink );
        startActivity(marketIntent);
	}
}
