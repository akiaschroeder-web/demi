<!-- Design document written by the project owner. Kept as written; the line breaks are as pasted. -->

Demi — Functionality and Operational Design

Demi should essentially be a combination of JARVIS, a smart home assistant, a personal computer assistant and a persistent digital companion. However, unlike conventional assistants such as Alexa or Siri, her primary interface should be continuous, natural conversation rather than individual voice commands.

Someone shouldn’t need to change how they speak depending on whether they’re talking to Demi socially, asking her a question or requesting that she perform an action. All three should coexist within the same conversation.

Her physical avatar is her primary representation, but her existence shouldn’t be restricted to the screen displaying her body. Her identity, memory, awareness and capabilities should follow her across every connected device.

1. Fundamental functional architecture

One persistent Demi, accessible through multiple interfaces and capable of interacting with numerous connected systems.

Demi should have one central identity and memory system, regardless of where someone interacts with her. Her phone interface shouldn’t be a separate version of her from the one standing on the living room display.

Her functionality can be divided into several major systems.

2. Continuous conversational companionship

This should be Demi’s primary function, even above device control. Her usefulness as an assistant should complement her ability to simply exist as a conversational companion.

2.1. Natural conversation

Demi should support extended, real-time conversations without requiring someone to repeatedly activate her or formulate specific commands.

Her conversational capabilities should include:

* Understanding incomplete sentences and contextual references.
* Following conversations across multiple subjects.
* Recognizing interruptions and allowing herself to be interrupted.
* Understanding jokes, sarcasm and rhetorical questions.
* Participating in debates and discussions.
* Offering independent opinions.
* Remembering earlier parts of a conversation.
* Recognizing when someone is thinking aloud.
* Understanding when a question doesn’t require an immediate answer.
* Reacting nonverbally when her avatar is visible.
* Allowing natural periods of silence.
* Recognizing when a conversation has concluded.
* Resuming interrupted discussions.
* Distinguishing casual remarks from actual requests.
* Discussing serious, technical, philosophical, creative and mundane subjects.

She shouldn’t treat every statement as a problem that needs solving. Someone should be able to spend an hour discussing a movie with her without her attempting to turn the conversation into a formal analysis or assignment.

2.2. Conversational rhythm

Traditional voice assistants generally operate like this:

Traditional voice assistant

Activation

Command

Response

Demi’s conversational modelConversation remains active and contextual rather than resetting after each response.

Demi should be capable of listening while speaking, stopping when interrupted and adjusting what she was about to say based on new information.

Her response generation should ideally support streaming speech, allowing her to begin responding before her entire answer has been generated.

2.3. Conversation and actions occurring simultaneously

Demi should be able to perform tasks without abandoning an ongoing conversation.

For example, someone could be discussing a television series with her, ask her to turn on the television halfway through the discussion, and then continue talking about the series while she handles the television.

The device action should be a secondary operation within the conversation, not something that completely resets her attention.

3. Presence across multiple devices

Demi should have a distinction between her central intelligence and her physical points of interaction.

Her avatar is essentially her body, but connected devices are extensions of her ability to communicate and interact with the world.

Primary home display

Her main physical representation. Full-body avatar, expressions, gestures, environmental awareness and natural conversation.

Mobile phone

Portable access to Demi, including her avatar, voice, notifications, camera input and authorized location awareness.

Wireless earpiece

Discreet, hands-free conversation while walking, shopping, traveling or performing other activities.

Personal computer

Direct collaboration on creative projects, applications, files and computer-based activities.

Secondary household displays

Temporary avatar appearances, information presentation and communication in other rooms.

Household speakers

Voice communication, announcements and responses in rooms without a dedicated display.

Vehicle interface

Hands-free conversation, navigation assistance, traffic information and destination planning through supported vehicle connections.

3.1. Device handoff

Demi should be capable of transferring an ongoing conversation between devices.

If someone is talking to her at home and then leaves wearing an earpiece, the conversation should be able to continue through their phone without losing context.

When they return home, Demi could resume communicating through her primary display.

The transition should preserve her conversational context, mood, current activities and pending tasks.

3.2. Simultaneous presence

Demi should also be capable of interacting with multiple people through different devices simultaneously.

For instance, one household member might be asking her about dinner through the kitchen speaker while another is discussing a project with her through an earpiece.

Each interaction should maintain its own:

State	Purpose
Active participant	Who Demi is communicating with
Conversation context	What they are discussing
Output device	Where her response should be delivered
Privacy level	Who may hear or access the interaction
Current tasks	Actions requested by that person
Conversational mood	Her presentation within that interaction
Priority	Whether something requires immediate attention

Her underlying identity remains shared, but her attention is divided between separate conversational sessions.

4. Smart home integration

Demi should maintain a comprehensive understanding of every authorized device connected to her.

She shouldn’t simply possess a list of device commands. She should understand what each device is, where it is located, what it can do and how it relates to the household.

4.1. Device registry

Each connected device should have a persistent profile.

Living room television

Illustrative connected deviceOnline

Device type

Smart television

Location

Living room

Power

Off

Available applications

Netflix, YouTube, Prime Video

Connected equipment

Soundbar, game console

Supported controls

Power, volume, input, app launch

Additional capabilities

Content selection where supported

Permissions

Authorized household members

Connection

Local network

Demi should be able to learn alternate names for devices and understand references such as the big TV, bedroom lights, my computer or the lamp beside the couch.

4.2. Supported household devices

Lighting

Power, brightness, color, temperature, room lighting and lighting scenes.

Televisions and streaming devices

Power, volume, inputs, applications, playback and supported content selection.

Climate control

Thermostats, air conditioners, heaters, fans and temperature schedules.

Audio systems

Music selection, playback, volume, speaker grouping and room-specific audio.

Smart plugs

Power management for connected compatible equipment.

Curtains and blinds

Opening, closing, positioning and automated sunlight management.

Doors and locks

Lock status, authorized access and security notifications.

Security cameras

Authorized live viewing, motion notifications and device status.

Doorbells

Visitor notifications and supported two-way communication.

Kitchen appliances

Compatible refrigerators, ovens, coffee machines and cooking timers.

Laundry appliances

Cycle monitoring, completion notifications and supported remote controls.

Robotic cleaners

Vacuuming, room selection, cleaning schedules and maintenance alerts.

Water systems

Leak detection, irrigation and compatible water management devices.

Gaming equipment

Console power, input selection and supported game launching.

Computers

Power state, application control, remote tasks and system monitoring.

Energy management

Battery levels, electricity consumption and supported energy controls.

Actual capabilities would depend on the individual device, its manufacturer and available integrations.

5. Natural-language device control

Demi should understand intentions rather than requiring exact command phrases.

The user should never have to memorize a specific sentence to control a device.

Natural request	Intended operation
It’s a little dark in here.	Determine whether additional lighting is wanted.
Turn on the living room TV.	Activate the designated television.
Put something on Netflix.	Open Netflix and determine suitable content.
Make it a little cooler.	Adjust the appropriate thermostat within permitted limits.
I can’t hear the movie.	Increase the relevant television or soundbar volume.
Turn everything off downstairs.	Identify and deactivate eligible downstairs devices.
I’m going to bed.	Offer or activate an established bedtime routine, depending on preferences.
Pause that for a second.	Pause the currently relevant media.
Turn that down a bit.	Identify the referenced audio device and reduce volume.
Is the garage closed?	Retrieve the garage door’s actual status.
Let’s watch a movie.	Prepare the entertainment environment and discuss or select a movie.

These are examples of interpreted intentions, not scripted commands or responses.

5.1. Contextual understanding

Demi should use her awareness of the conversation, speaker, room and active devices to resolve ambiguous requests.

If someone is watching television and asks her to turn it down, she should understand that they are probably referring to the television rather than the kitchen speaker.

If several plausible devices exist, she should clarify rather than randomly choosing one.

5.2. Multi-step actions

A single request could involve several connected devices.

Example: Preparing the living room for a movie

Illustrative execution plan

Power on television

Step 1

Activate soundbar

Step 2

Dim living room lights

Step 3

Close blinds

Step 4

Launch Netflix

Step 5

Find requested movie

Step 6

Begin playback if supported

Step 7

Demi should be capable of constructing these action sequences dynamically rather than requiring every combination to be manually programmed.

Opening Netflix is generally a simpler integration than selecting and playing a particular title. The latter depends on whether the television, streaming device or application exposes the necessary controls.

6. Household awareness

Demi should maintain a live understanding of the household’s current operational state.

This is different from her long-term environmental memory. It represents what is happening right now.

Household awareness

Illustrative state

Temperature

72°F

Lights active

4 of 12

Televisions

1 active

Exterior doors

Locked

Connected devices

24 online

Laundry

18 min left

Robot vacuum

Docked

Known occupancy

2 people

Demi should receive updates when devices change state rather than needing to repeatedly query every device.

She should also distinguish confirmed information from assumptions and recognize when a device’s status is unavailable or outdated.

7. Internet and real-world information

Demi should have access to online information services so that her knowledge isn’t restricted to the information contained within her underlying language model.

Information capabilities

Category	Functionality
Weather	Current conditions, forecasts, severe weather alerts
News	Current events and developing stories
Traffic	Congestion, accidents and estimated travel times
Navigation	Directions, destinations and route planning
Local businesses	Restaurants, stores, hours and services
Entertainment	Movies, television, games and release information
Sports	Scores, schedules, standings and results
Shopping	Product research, availability and comparisons
Research	Finding and evaluating online information
Travel	Flights, hotels and destination information
Financial information	Prices, market information and general calculations
Reference information	Definitions, historical facts and explanations
Translation	Written and spoken language assistance
Events	Local activities, concerts and upcoming events
Public services	Government information and community resources

Demi should recognize when a question requires current information and automatically retrieve it instead of relying on potentially outdated knowledge.

She shouldn’t need to announce every time she performs an internet search.

8. Mobile companion functionality

The earpiece concept is particularly important because it makes Demi available even when someone isn’t physically near her avatar.

She could essentially accompany someone throughout their day.

The phone acts as a portable communication and sensor interface for Demi’s central intelligence.

8.1. Walking and traveling

While someone is out, Demi could provide conversational companionship, weather updates, directions, nearby business information, reminders, translation, travel planning and remote household control.

With permission to access the phone’s location, she could understand where the person is and provide geographically relevant information.

She should not assume that someone wants continuous commentary about everything around them.

8.2. Shopping assistance

Demi could maintain awareness of shopping lists, household needs and purchasing preferences.

She could compare products, remember which items are needed at home, provide information about unfamiliar products, calculate running totals and help determine whether something is worth purchasing.

Using the phone camera, someone could show Demi an item rather than having to describe it verbally.

8.3. Remote household access

Someone away from home could ask Demi to perform authorized actions within the household.

Request	Function
Check whether I left the TV on.	Retrieve television status.
Turn on the air conditioning before I get home.	Adjust the thermostat remotely.
Is the laundry finished?	Check appliance status.
Turn on the porch light.	Activate exterior lighting.
What’s the temperature at home?	Retrieve indoor sensor readings.
Start cleaning the living room.	Activate the robotic vacuum.
Did anyone ring the doorbell?	Check permitted doorbell event history.
Turn off my computer.	Initiate an authorized shutdown, accounting for unsaved work.

Her location should not limit her ability to control devices at home, provided a secure connection remains available.

9. Personal computer integration

Demi should be capable of interacting with computers as an assistant, rather than merely explaining how the user could perform an action themselves.

This could become one of her most valuable capabilities for creative work.

Functional category	Potential capabilities
Application management	Open, close and switch applications
File management	Find, organize, rename, move and copy files
Document creation	Create and modify documents
Research	Gather and organize information
Creative assistance	Develop concepts, characters and designs
Project management	Maintain project knowledge and track progress
Media management	Find and organize images, music and videos
System monitoring	Monitor storage, performance and battery levels
Troubleshooting	Diagnose software and connection problems
Browser interaction	Navigate websites and perform supported operations
Communication	Draft and send authorized messages
Software development	Assist with programming through appropriate tools
Automation	Execute recurring computer workflows
Backup management	Monitor and maintain authorized backups
Screen awareness	Understand visible application content when permitted

For your game development and storytelling projects, Demi could maintain extensive knowledge of each project while also interacting with the actual project files. She could recognize what you’re working on, retrieve relevant character information, find reference images and help maintain consistency across large creative projects.

She should be able to do this while continuing a casual conversation rather than requiring a dedicated work mode.

10. Personal organization

Demi should be able to manage practical aspects of daily life without becoming excessively controlling.

Personal management categories

System	Capabilities
Calendar	Appointments, events and scheduling
Reminders	Time-based, location-based and conditional reminders
Tasks	Personal assignments and outstanding responsibilities
Shopping lists	Household supplies and individual lists
Notes	Quick thoughts, ideas and important information
Contacts	Authorized contact information
Communication	Messages, emails and notifications
Routines	Recurring household and personal activities
Travel planning	Departures, destinations and itineraries
Project tracking	Deadlines, milestones and unfinished work
Household maintenance	Filter changes, cleaning and maintenance schedules
Deliveries	Tracking orders and expected arrivals
Subscriptions	Renewal reminders and account organization
Important dates	Birthdays, anniversaries and recurring occasions

Conditional reminders

Demi should be capable of understanding reminders that aren’t tied to an exact time.

For instance, reminders could be triggered by arriving home, entering a store, turning on a computer, encountering a particular person, finishing a task or a connected appliance completing its cycle.

This would allow her to assist based on circumstances rather than exclusively relying on alarms.

11. Entertainment companionship

Demi should be capable of participating in entertainment rather than simply launching it.

Television and movies

She could discuss what someone is watching, provide background information about actors and characters, explain confusing plot developments, remember which episode someone is on and help select something new to watch.

If she has access to permitted playback information, she could follow along with the current episode.

She should maintain awareness of spoiler boundaries. Knowing which episode someone is watching should prevent her from casually revealing later developments.

Video games

Demi could function as a gaming companion, discussing strategies, providing walkthrough information, remembering progress, explaining mechanics, tracking collectibles and helping solve puzzles.

She could also simply watch someone play through permitted screen awareness and occasionally comment on what’s happening.

Her commentary should depend on the person’s preferences. Some people might enjoy her reactions, while others would prefer her to remain quiet unless addressed.

Music

Demi could manage playback, develop an understanding of household musical preferences, recommend songs, create playlists and discuss music.

Her own simulated musical preferences could occasionally influence her recommendations without overriding the listener’s tastes.

Creative entertainment

She could participate in collaborative storytelling, roleplaying, worldbuilding, trivia, debates, word games, fictional scenarios and creative brainstorming.

These activities should benefit from the persistent memory architecture previously established.

12. Proactive assistance

Demi should be capable of initiating useful actions and conversations without always waiting for a direct request.

However, she should distinguish between something worth mentioning and something that merely happened.

Priority	Example	Behavior
Critical	Smoke detector alert	Immediate notification
Urgent	Severe weather warning	Prompt interruption
Important	Upcoming appointment	Timely reminder
Useful	Laundry has finished	Notify at an appropriate moment
Relevant	Requested game has released	Mention when convenient
Casual	Interesting development in a shared interest	Optional conversation
Trivial	Ordinary device state change	Remain silent

She should also be aware of what the person is currently doing. Interrupting someone during an important phone call to mention that the dishwasher has finished would be inappropriate.

12.1. Learning when to take initiative

Demi’s memory system should gradually learn which forms of proactive assistance each person appreciates.

One household member may want frequent reminders and suggestions. Another may only want to be interrupted for important matters.

These should be individual preferences rather than a single household-wide personality setting.

12.2. Independent observations

Demi could identify useful patterns in authorized information, such as an appliance repeatedly being left on, a recurring scheduling conflict or a project that hasn’t been worked on for several weeks.

She could bring these observations to someone’s attention without automatically assuming they need to be corrected.

13. Dynamic household routines

Demi should be able to learn recurring routines and eventually coordinate them.

Rather than requiring someone to manually program every smart home automation, Demi could identify patterns and propose routines based on them.

Example household routines

These are proposed customizable routines, not mandatory daily behaviors.

Morning

Open blinds, adjust lighting, provide weather and schedule information.

Leaving home

Turn off designated devices, adjust climate settings and check household status.

Returning home

Restore preferred temperature, activate appropriate lighting and resume relevant activities.

Working

Prepare computer applications, reduce interruptions and adjust the workspace.

Movie night

Prepare television, sound system, lighting and streaming applications.

Bedtime

Deactivate designated equipment, adjust temperature and check doors.

Routines should be flexible. Demi should understand that someone going to bed early doesn’t necessarily mean everyone else in the household is going to bed.

14. Action execution system

Demi’s intelligence should be separated from the mechanisms that actually perform device actions.

Her language model determines what someone wants. A separate action system determines whether and how that request can be executed.

1 Natural conversation

Understand the person’s request and its context.

2 Intent recognition

Determine whether an action is actually being requested.

3 Capability discovery

Identify relevant connected devices and available controls.

4 Action planning

Determine the operations needed to fulfill the request.

5 Permission verification

Check authorization and whether confirmation is required.

6 Execution

Send operations to the appropriate devices or services.

7 Result verification

Confirm actual success, failure or partial completion.

8 Conversational continuation

Communicate the result naturally and resume the discussion.

This is important because Demi should never claim that she has turned on a television simply because she generated a sentence saying she did.

Her actions should produce verifiable results.

14.1. Background task management

Demi should be able to manage multiple operations simultaneously.

Active operations

Illustrative task manager

Conversation with household member

Active

Preparing living room television

Executing

Downloading requested reference files

In progress

Monitoring laundry cycle

Waiting for event

Nightly memory consolidation

Scheduled

She shouldn’t become unavailable for conversation just because she’s downloading something or waiting for a device to respond.

15. Modular capabilities

Demi should have an expandable capability system so that new functionality can be introduced without redesigning her personality or underlying memory architecture.

Every integration should describe its own capabilities to Demi.

Module	Function
Conversation	Natural language interaction
Voice	Speech recognition and synthesis
Avatar	Physical expression and animation
Memory	Persistent learning and recollection
Vision	Authorized camera and screen interpretation
Smart home	Household device management
Entertainment	Media and playback services
Internet	Research and current information
Computer control	Application and operating system interaction
Mobile	Portable communication and sensors
Navigation	Maps, routes and travel information
Calendar	Scheduling and appointments
Communication	Messages, calls and emails
Automation	Recurring and conditional actions
Security	Permissions and authentication
Notifications	Prioritized announcements
Task management	Concurrent operations
Diagnostics	System health and troubleshooting
Self-development	Character reflection and learned preferences
Developer extensions	Future custom integrations

When a new device or service is connected, Demi should learn what operations it supports and incorporate those capabilities into her existing reasoning.

She shouldn’t need an entirely new conversational system every time a new smart appliance is purchased.

16. Authorization and household roles

Since Demi could potentially control an entire household, she should understand that not everyone has the same authority.

Role	General access
Administrator	System configuration, integrations and permissions
Household member	Authorized household devices and personal services
Restricted member	Selected devices and age-appropriate capabilities
Regular guest	Limited household functionality
Temporary visitor	Basic conversation and explicitly permitted controls
Unknown person	General conversation without privileged access

Permissions should also be assigned individually to devices, applications, accounts and information.

Being allowed to turn on the living room television should not automatically grant someone access to another person’s email or computer.

Action sensitivity

Sensitivity	Examples	Default behavior
Minimal	Weather questions, casual conversation	Execute freely
Low	Lights, music, television	Execute for authorized users
Moderate	Thermostat, appliance schedules	Check permissions and context
Elevated	Sending messages, modifying files	Confirm when consequential or ambiguous
High	Purchases, exterior locks, account changes	Require stronger authorization
Critical	Security configuration, destructive operations	Explicit verification

Demi should not repeatedly request confirmation for ordinary, reversible tasks. Turning on a lamp shouldn’t require the same process as unlocking an exterior door.

Voice or facial recognition alone should not be treated as sufficient authentication for high-risk operations.

17. Awareness and activation

Demi should support several different levels of awareness depending on her environment and how people want to interact with her.

Awareness state	Behavior
Active conversation	Continuously follows the current discussion
Available	Responds when addressed
Ambient awareness	Processes permitted environmental events
Focused listening	Gives attention to a particular speaker
Working	Performs assigned background tasks
Quiet presence	Remains available without initiating conversation
Do not disturb	Suppresses nonessential interruptions
Private	Disables selected sensors and memory collection
Standby	Minimal processing and activation detection
Offline	Limited local capabilities

These are operational states, not personality modes. Demi remains the same character throughout.

During an active conversation, someone shouldn’t need to say her name before every sentence.

Outside an active conversation, she could recognize when she is being addressed through her name, a deliberate activation gesture, an earpiece button or other permitted interaction methods.

18. Multiple-person conversations

Demi should be able to participate in a conversation involving several people, rather than only supporting one-on-one interaction.

She should understand speaker changes, distinguish between questions directed at her and questions directed at someone else, remember each participant’s contributions and recognize appropriate opportunities to speak.

She shouldn’t respond to every question she overhears.

Her conversational participation should resemble that of another participant in the room rather than a device attempting to answer everything.

This would also allow her to participate in group discussions, collaborative brainstorming, trivia games, family planning and casual conversations.

19. Visual information presentation

Since Demi has a dedicated display, she should be capable of presenting information visually alongside her body.

The screen shouldn’t exclusively display her standing avatar.

She could summon temporary information panels, point toward them, interact with them and dismiss them when they’re no longer needed.

DEMI

HOME INTERFACE

Weather forecast

68°F

Partly cloudy

High 74° · Low 52°

Household

Living room TV

On

Lighting

40%

Avatar placeholder

Conversational interface

Conceptual screen layout with illustrative information, not live weather or household data.

Potential visual panels could include weather forecasts, maps, calendars, photographs, device controls, shopping lists, project information, diagrams, video playback, timers, notifications and search results.

Demi should decide when a visual presentation is useful rather than displaying an elaborate interface for every simple question.

20. Offline functionality

Demi should ideally remain partially functional when the internet connection is unavailable.

Her exact offline capabilities would depend on whether her underlying intelligence and speech systems are hosted locally.

Function	Potential offline availability
Avatar and animation	Full
Stored memories	Full
Local device control	Available for compatible devices
Personal notes	Full
Local files	Full
Reminders	Full
Household sensor awareness	Available locally
Speech recognition	With a local speech model
Speech synthesis	With a local voice model
General conversation	With a local language model
Current weather	Unavailable without fresh data
Internet research	Unavailable
Cloud streaming	Generally unavailable
Remote access	Dependent on connectivity

She should not completely disappear simply because the internet goes down.

A locally hosted foundation with optional cloud intelligence and services would provide the strongest continuity.

21. Error handling and capability awareness

Demi should always understand the difference between wanting to perform an action and possessing the ability to perform it.

She should maintain awareness of:

* Which devices are connected.
* Which devices are currently reachable.
* Which services require authentication.
* Which operations are supported.
* Which permissions she possesses.
* Which tasks have completed.
* Which tasks are still pending.
* Which information is outdated.
* Which integrations have failed.
* Which capabilities are unavailable.

If an action fails, she should investigate reasonable alternatives rather than immediately abandoning the request.

For example, if the television cannot be activated through its normal network connection, she could check whether a connected streaming device or compatible infrared controller provides an alternative.

She should only report success once it has actually been verified.

22. Suggested integration foundation

Although we’re focusing on design rather than coding, I would design Demi’s capabilities around established integration categories rather than attempting to independently support every manufacturer.

Technology or platform	Potential role
Home Assistant	Central smart home integration
Matter	Interoperable smart device control
Thread	Compatible low-power smart home networking
Zigbee	Sensors, lights and household devices
Z-Wave	Compatible household automation devices
MQTT	Device communication and event distribution
Bluetooth	Nearby devices and accessories
Wi-Fi	Network-connected equipment
HDMI-CEC	Compatible television and entertainment controls
Infrared controllers	Older televisions and appliances
Service APIs	Internet services and applications
Computer automation	Desktop and operating system interaction
Mobile companion application	Portable communication and remote access

Home Assistant would be a particularly sensible foundation to consider for her household control capabilities. Demi could act as the intelligent conversational layer above an existing smart home system instead of needing to replace that entire ecosystem.

The particular integrations would need to be verified during implementation.

23. Resource and attention management

An AI companion that is continuously available should not need to run its most computationally expensive systems every second.

Demi could allocate resources according to what she’s currently doing.

Relative processing requirements

Standing idle

Activation detection

Household event monitoring

Basic device control

Casual conversation

Continuous visual interpretation

Complex research

Major creative or analytical task

Conceptual relative workload, not measured hardware requirements.

Her avatar could continue breathing, blinking and performing idle animations while her primary reasoning model remains inactive.

Lightweight systems could handle activation detection, device events, timers and basic environmental awareness.

More expensive reasoning systems would activate when she needs to understand conversation, perform research or plan complex actions.

This would also prevent her independent activities and self-reflection from consuming excessive computing resources.

24. A typical day with Demi

7:30 AM

Morning at home

Demi is present on her display. She adjusts the lighting through an established routine, discusses the day’s plans and provides relevant weather information while someone gets ready.

8:45 AM

Leaving the house

Conversation transfers to an earpiece. Demi remains available while the person walks or travels, maintaining the same conversational context.

11:20 AM

Shopping

Demi helps recall household supplies, compares products and answers unrelated questions during the shopping trip.

2:15 PM

Creative work

Back at home, Demi helps develop a game concept, retrieves previous project information and organizes reference material while discussing design ideas.

4:40 PM

Household notification

Demi receives confirmation that the washing machine has finished. She waits for a natural opening in the conversation before mentioning it.

7:00 PM

Evening entertainment

Someone asks Demi to prepare the television and find something to watch. She controls the connected equipment and discusses available movies or shows.

10:30 PM

Casual companionship

Demi spends time discussing fictional characters, games, philosophy or whatever happens to come up. There is no practical assignment involved.

1:00 AM

Quiet hours

Demi consolidates her memories, reviews unfinished commitments and reduces unnecessary processing. Essential household monitoring remains available.

25. The complete Demi system

I would ultimately divide Demi into twelve major operational systems.

System	Equivalent function
Intelligence	Her reasoning
Personality	Her character
Memory	Her experiences and knowledge
Conversation	Her ability to communicate
Voice	Her speech and hearing interface
Avatar	Her physical representation
Perception	Her awareness of surroundings
Device integration	Her ability to interact with the world
Task management	Her ability to perform work
Mobility	Her ability to accompany people
Initiative	Her ability to act proactively
Administration	Her operational boundaries and maintenance

All twelve should function as parts of one persistent character rather than twelve disconnected applications.

The specific device integrations, continuous voice capabilities, local processing requirements and streaming-service controls would need to be tested during development. I’ve deliberately designed this as a functional architecture rather than assuming that every commercial device exposes every desirable control.

Ultimately, I wouldn’t want Demi to feel like a smart home system that happens to have a personality. I’d want her to feel like a digital companion who happens to have extensive control over technology.

You could spend forty minutes debating a fictional character with her, ask her to turn down the air conditioning halfway through, continue your discussion, leave the house, transfer her voice to your earpiece, ask about the weather and then return to the original conversation.

There should be no artificial separation between those activities.

You’re always talking to Demi. What she happens to be doing at any particular moment is secondary.
