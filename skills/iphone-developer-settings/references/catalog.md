# Settings -> Developer on iPhone Air

This map comes from screenshots and the XCUITest accessibility tree on a physical iPhone Air running iOS 27.2.1 (24B156) in English. The root contains 52 cells, including 22 switches. Numbers follow the order in this snapshot and serve only for cross-checking. On another build, recheck presence, type and availability.

Identifiers belong to cells inside Developer. To select a switch, find the child Switch with the same name. For navigation, use the cell with the exact ID. Commands and buttons in a row may run an operation immediately. Details and limits are in the [nested screen notes](panels.md). The reader uses Item, ID and Element to recognize known rows and switches without reporting arbitrary labels.

| No. | Item | ID | Element | What to check |
|---|---|---|---|---|
| 1 | Paired Computers | `PAIRED_MACS` | screen | Trusted computers. Do not disclose names or remove pairings. |
| 2 | Enable UI Automation | `UIAGroup.0` | switch | Permission to control the interface. Turning it off may interrupt the check itself. |
| 3 | Hang Detection | `HANGTRACER_EXTERNAL_CONFIGURE` | screen | Detects hangs longer than 250 ms in monitored apps. |
| 4 | Performance Trace | `PERFORMANCE_TRACE` | screen | Performance tracing. Changes require an iPhone restart. |
| 5 | Network Link Conditioner | `NLC` | screen | Simulates bandwidth, packet loss and delay. |
| 6 | Network Override | `NCO` | screen | Network cost flag and 5G preference. |
| 7 | Quick Switch | `QUICK_SWITCH` | screen | Tests enrollment states. The phone number list contains personal data. |
| 8 | L4S | `L4S_SETTINGS` | screen | System mode, or L4S forced on or off. |
| 9 | Responsiveness | `NetQualGroup` | Test button | The Test button measures network responsiveness under load in RPM. Generates traffic. |
| 10 | Associated Domains Development | `DEVELOPER_SWC` | switch | Universal Links. Development mode for associated domains. |
| 11 | Diagnostics | `UNIVERSAL_LINKS_DIAGNOSTICS` | screen | Universal Links. Checks a URL for opening an app. |
| 12 | Authentication Services | `AUTHENTICATION_SERVICES_DEVELOPER_SETTINGS` | screen | Tests password autofill, saving and generation rules. |
| 13 | Passwords App Testing | `PASSWORDS_DEVELOPER_SETTINGS` | screen | Tests the Passwords app. Available elements depend on the system. |
| 14 | Home Extensions | `HOME_EXTENSIONS` | screen | Tests installation and matching of Home extensions. |
| 15 | Development Postbacks | `ADATTRIBUTIONKIT_DEVELOPMENT_POSTBACKS` | screen | Configures, transmits and clears test postbacks by Bundle ID. |
| 16 | AdAttributionKit Developer Mode | `ADATTRIBUTIONKIT_DEVELOPER_MODE_ENABLED` | switch | Speeds up AdAttributionKit and SKAdNetwork postbacks and reduces privacy protection. Turns off automatically after two weeks. |
| 17 | Run Throughput Test | `THROUGHPUT_TEST` | test | Row with a disclosure arrow. Treat it as starting a network test until proven otherwise. |
| 18 | Fast App Termination | `STATE_RESTORATION_GROUP.0` | switch | Terminates apps when they enter the background. Affects every return and restoration check. |
| 19 | Local Experiences | `APP_CLIPS_LOCAL_EXPERIENCES` | screen | Registers local App Clips experiences. |
| 20 | Diagnostics | `APP_CLIPS_DIAGNOSTICS` | screen | App Clips. Checks a URL for invoking a clip. |
| 21 | Clear Experience Cache | `APP_CLIPS_CLEAR_CACHES` | command | Clears the App Clips cache. Local experiences do not use it. |
| 22 | Additional Logging | `ADDITIONAL_LOGGING` | switch | Wallet. Extended logging. |
| 23 | Allow HTTP Services | `ALLOW_HTTP_SERVICES` | switch | Wallet. Allows HTTP for service tests. |
| 24 | Disable Rate Limiting | `DISABLE_RATE_LIMITING` | switch | Wallet. Turns off request rate limiting. |
| 25 | Reset Media Services | `RESET_MEDIA_SERVICES` | command | Resets media services. May interrupt playback and recording. |
| 26 | Use Route Sharing Policy | `USE_ROUTE_SHARING_POLICY` | switch | AirPlay. Tests the playback route for apps with long-form content. |
| 27 | Reset Local Data on Next Launch | `RESET_LOCAL_DATA_ON_NEXT_LAUNCH` | switch | News. Resets the local cache on next launch. Account for the deferred action. |
| 28 | TV Provider | `VideoSubscriberAccountSettings` | screen | Tests the TV provider and token expiration. |
| 29 | TV App | `VideoSubscriberAccountTVAppSettings` | screen | Test accounts added by developer apps. |
| 30 | Reindex All Items | `REINDEX_ALL_ITEMS` | command | CoreSpotlight. Requests a full reindex. |
| 31 | Reindex All Items with Identifiers | `REINDEX_ALL_ITEMS_WITH_IDENTIFIERS` | command | CoreSpotlight. Requests a reindex with identifiers. |
| 32 | WidgetKit Developer Mode | `WIDGETKIT_DEVELOPER_MODE_ENABLED` | switch | Removes the normal WidgetKit limits for debugging. Repeat the check with normal limits. |
| 33 | Display Recent Shortcuts | `DISPLAY_DONATIONS_SPOTLIGHT` | switch | Shows recently donated shortcuts in suggestions instead of predictions. |
| 34 | Display Upcoming Media | `DISPLAY_UPCOMING_MEDIA` | switch | Shows donated Upcoming Media Intents in search. |
| 35 | Display Donations on Lock Screen | `DISPLAY_DONATIONS_LOCKSCREEN` | switch | Shows recent shortcuts on the Lock Screen. Consider privacy. |
| 36 | Force Sync Shortcuts to Watch | `SIRI_ACTIONS_SYNC_WATCHOS` | command | Forces a sync with Apple Watch. The watch must be charging. |
| 37 | Allow Any Domain | `SIRI_EVENT_SUGGESTIONS_TESTING_ALLOW_ANY_DOMAIN` | switch | Siri Event Suggestions. Allows unapproved domains in Mail and Safari. |
| 38 | Allow Unverified Sources | `SIRI_EVENT_SUGGESTIONS_TESTING_ALLOW_UNVERIFIED_DOCUMENTS` | switch | Siri Event Suggestions. Relaxes DKIM and SSL source checks. |
| 39 | Enable MIDI-CI | `MIDI_CI_API_BETA_ENABLE` | switch | MIDI-CI testing. |
| 40 | Pre-Release Beta Firmware | `AirPodsFirmwareSeeding` | screen | Test firmware for AirPods. Do not change device participation in the beta program during inspection. |
| 41 | Enrollment SSO | `DEVICE_MANAGEMENT_ESSO` | screen | Tests single sign-on during device enrollment. |
| 42 | App Managed Features | `APP_MANAGED_FEATURES_DEVELOPER_SETTINGS` | screen | Selects a provider app and tests managed features. Fields save automatically. |
| 43 | Metal HUD | `METAL_HUD_CONFIG` | screen | HUD display, logging, metrics, position and size. The settings are independent. |
| 44 | HID Logging | `BLUETOOTH_TESTING_HID_LOGGING_ENABLE` | switch | Bluetooth. Additional PacketLogger capture of HID traffic. |
| 45 | Heart Rate Logging | `BLUETOOTH_TESTING_HRM_LOGGING_ENABLE` | switch | Bluetooth. Additional capture of heart rate sensor traffic. Sensitive data. |
| 46 | Show Audio Output in Settings | `PREFERRED_AUDIO_ROUTE_TESTING` | switch | Tests Siri audio output selection when connected to car Bluetooth. |
| 47 | Sandbox Apple Account | `SANDBOX_ACCOUNT_BUTTON` | account | Test purchases. Do not disclose the address, sign in or sign out during inspection. |
| 48 | Notify About Score Submissions | `NOTIFY_ABOUT_SCORE_SUBMISSIONS_ENABLED` | switch | Game Center. In-game banner when a score is submitted to a leaderboard. |
| 49 | Development Overrides | `BACKGROUND_ASSETS_DEVELOPMENT_OVERRIDES` | screen | Managed Background Assets. Test HTTPS server for asset packs. |
| 50 | Resource Upload Test Mode | `PHOTOS_UPLOAD_DEVELOPER_MODE` | switch | Photos. Tests resource uploads by background extensions. |
| 51 | Enable Workout Series Aggregation | `HEALTHKIT_WORKOUT_SERIES_AGGREGATION_ENABLED` | switch | HealthKit. Saves workout data to live series. |
| 52 | Wireless Insights | `WIRELESS_INSIGHTS_TESTING.0` | screen | Simulates Wireless Insights Service predictions. Start and stop are separate. |
