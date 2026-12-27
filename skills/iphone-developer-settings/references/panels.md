# Nested Developer screens

Numbers refer to the [catalog](catalog.md). Coverage includes 22 transitions from Developer and additional network and HUD option screens on iPhone Air with iOS 27.2.1. Some labels are visible only in screenshots. The original survey skipped changes, data transmission, resets and test runs. Elements hidden behind disabled switches may appear only after settings change. Labels shown here with a trailing `...` use a single ellipsis character in the UI.

## Access and performance

- **1 - Paired Computers** - list of paired computers. To check access, it is enough that the required pairing exists. Do not disclose names or use removal actions.
- **2 - Enable UI Automation** - in the Developer root. Read the value from the named `Switch` with ID `UIAGroup.0`. It can contain a second, unnamed child switch. Both represent one setting. If UI Automation is off, the owner may need to enable it on the phone before XCUITest can run. Check the system Developer Mode separately.
- **3 - Hang Detection** -> `HANGTRACER_EXTERNAL_HANG_TOGGLE` (Enable Hang Detection). According to the label, iOS collects diagnostics for hangs longer than 250 ms in monitored apps. No other settings are visible while the option is off.
- **4 - Performance Trace** -> `PERFORMANCE_TRACE_ENABLED` (Enable Performance Trace). The system label requires a device restart when turning it on or off. Until the restart, distinguish the selected value from actual trace activity. Do not restart the phone only to check the setting.
- **18 - Fast App Termination** applies globally. Only use it for a specific restoration test on a dedicated phone. For that test, record the initial state, make an observable change in the app, send it to the background and return. Check for a new process and the saved data. This is a different scenario from measuring a normal return from the background.

## Network

- **5 - Network Link Conditioner**. `Enable` controls whether conditioning applies. `isSelected` on a row shows the selected profile. A profile can remain selected while `Enable` is off. Do not enable conditioning on top of an unknown profile. When working over Wi-Fi, arrange a local way for the owner to restore the setting in advance, in case the profile breaks the control connection.
  - Presets include 100% Loss, 3G, DSL, Edge, High Latency DNS, LTE, Very Bad Network, Wi-Fi, Wi-Fi 802.11ac. There is also Add a profile...
  - To inspect a profile, use the child More Info button in its row. Tapping the row itself selects the profile. The 100% Loss details include In/Out Bandwidth, Packet Loss and Delay, DNS Delay, Protocol, Interface and Duplicate Profile... Inbound and outbound packet loss are both 100%. Done closes the details. Do not duplicate or create a profile just to read values.
- **6 - Network Override**. The observed internal title is `NETWORK_OVERRIDE`. Cellular Cost offers Default and Set to Inexpensive. Wi-Fi Cost also offers Set to Expensive. The chosen row has the selected flag. Prefer 5G Over Wi-Fi is an independent switch.
- **7 - Quick Switch**. Enable Developer Override, Enrollment State and Phone Numbers. State selection is unavailable while the override is off. Do not extract phone numbers.
- **8 - L4S**. Read the selected row among System, Force Enable and Force Disable.
- **9 and 17**. Responsiveness -> Test and Run Throughput Test are different operations. The first measures network round trips per minute under load. The second row has a disclosure arrow, but its name suggests it may start the load immediately. Both were skipped during inspection.
- **52 - Wireless Insights**. Read `SIMULATION_MODE` separately from the simulation controls. The presence of `START_SIMULATION_BUTTON` and `STOP_SIMULATION_BUTTON` does not prove that a simulation is running. Two blocks use the prefixes `0.` and `1.`, followed by `START_TIME_LABEL` (seconds), `START_TIME` (slider), `IMPACT` and `CONFIDENCE` (High, Medium, Low). Do not interpret slider position percentages as seconds. Other Simulation Mode options are unconfirmed.

## Links, authentication, purchases and attribution

- **10-11 - Universal Links**. Associated Domains Development and the Diagnostics form with a URL field. Select `UNIVERSAL_LINKS_DIAGNOSTICS`. Confirm the field's purpose from the Universal Links label before entering text. Use a test URL without secrets.
- **12 - Authentication Services**. The Authentication Services Testing screen describes Password Manager Resources rules and has an Open Commit button with a changing hash. Inspection does not require following the link.
- **13 - Passwords App Testing**. Only the heading was visible in the tested configuration. Do not conclude that switches are off.
- **14 - Home Extensions**. Force Installation Instructions and Local Extension Name Matching are independent modes for installation instructions and finding local extensions by name.
- **15-16 - Development Postbacks**. Bundle ID field, Configure Development Postbacks, Transmit Development Postbacks and Clear Development Postbacks. Configure is unavailable when the field is empty. Transmission and clearing are separate actions. The AdAttributionKit Developer Mode switch is in the root and also affects SKAdNetwork.
- **19-21 - App Clips**. Local Experiences -> Register Local Experience... (`addURLOverride`). Diagnostics requires `APP_CLIPS_DIAGNOSTICS` and the App Clips label on the URL form. Clear Experience Cache is a separate command in the root.
- **47 - Sandbox Apple Account**. The row label may contain an account address. The presence of the row alone does not confirm sign-in. When a check is authorized, report only the necessary status. Do not export account details or confirm purchases automatically.

## System services and accessories

- **28 - TV Provider**. Cache Buster, Disable Timeouts, Simulate Expired Token and Add TV Provider.
- **29 - TV App**. List of test accounts from apps. The empty-list text was visible in a screenshot, while the tree exposed only the heading.
- **40 - Pre-Release Beta Firmware**. The AirPods Testing screen has per-accessory switches and a Learn more... link. The list varies. Do not save device names.
- **41 - Enrollment SSO**. Enable Testing Mode. Do not initiate device enrollment during a check.
- **42 - App Managed Features Testing**. Provider App, Provider Configuration with Name, Full Name and Phone Number, Enable App Managed Features, Trigger Provider Check-In, Logo Preview and Choose Image... Some elements are inactive without a selected provider. According to the screen label, the configuration saves automatically and enabling it causes enrollment. Do not enter sample data for inspection.
- **49 - Development Overrides**. URL Override for a Managed Background Assets test server. The screen specifies HTTPS, a host and a port without a path. Do not replace the address during a check.

## 43 - Metal HUD

**Show Metal Performance HUD** and **Log Metal Performance** are separate switches. After HUD display changes, the system requires the target app to restart. To check the effect, open a Metal scene in the app and check the panel itself. Label measurements taken with the panel and logging separately.

**Location** opens nine positions. The top row contains Top-Left, Top-Center and Top-Right. The middle row contains Center-Left, Centered and Center-Right. The bottom row contains Bottom-Left, Bottom-Center and Bottom-Right. Read the choice through `isSelected`. The **Opacity** and **Scale** sliders are separate. In this snapshot they appeared in that order, both without an accessible label in the tree. Check visible labels and positions before making changes. The AX percentage value describes the slider position.

Besides **Performance Insights**, the screen has 19 metric switches. In the English interface, IDs matched the labels.

| Group | Items |
|---|---|
| Device and layer | Metal Device, Layer Size and Present Mode, Layer Scale and Pixel Format |
| Resources and modes | Memory, Refresh Rate, Thermal State, Game Mode |
| Frames | FPS, FPS Graph, Frame Number, GPU Time, Frame Interval, Frame Interval Graph, Frame Interval Histogram, Present Delay |
| Commands and processing | Command Buffer and Encoder Count, Encoder Time and GPU Timeline, Shader Compiler, MetalFX |

**FPS Graph** was verified separately in a temporary test on the English iPhone Air. An offscreen switch can report a zero frame. After scrolling, the named switch covered the whole row. Its nested switch was the tappable control. The row can report the previous value immediately after a tap. Reopen the panel to confirm the new value and repeat that check after restoring it.

**Reset Metric Values** and **Reset** are different buttons. To restore settings after a temporary check, restore only the changed values. Do not use a general reset.
