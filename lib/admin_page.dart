import 'package:flutter/material.dart';
import 'login_page.dart';
import 'dashboard.dart';
import 'examresult.dart';
import 'user_list_page.dart';
import 'question_list_page.dart';
import 'topic.dart';

class AdminPage extends StatefulWidget {
  const AdminPage({super.key});

  @override
  State<AdminPage> createState() => _AdminPageState();
}

class _AdminPageState extends State<AdminPage> {
  String selectedPage = 'Dashboard';
  final Set<String> _visitedPages = {'Dashboard'};
  final Map<String, Widget> _pageCache = {};
  double _sidebarWidth = 150;
  static const double _minSidebarWidth = 120;
  static const double _defaultSidebarWidth = 150;
  static const double _maxSidebarWidth = 360;
  bool _isResizingSidebar = false;

  final List<String> menuItems = [
    'Dashboard',
    'Users',
    'Topics',
    'Questions',
    'Results',
    'Settings',
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final availableMaxWidth = (constraints.maxWidth * 0.45)
                .clamp(_minSidebarWidth, _maxSidebarWidth)
                .toDouble();
            final sidebarWidth = _sidebarWidth
                .clamp(_minSidebarWidth, availableMaxWidth)
                .toDouble();

            return Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // RESIZABLE LEFT SIDEBAR
                SizedBox(
                  width: sidebarWidth,
                  child: Column(
                    children: [
                      SizedBox(
                        height: 60,
                        child: Row(
                          children: [
                            IconButton(
                              tooltip: 'Back to Login',
                              onPressed: () {
                                Navigator.pushAndRemoveUntil(
                                  context,
                                  MaterialPageRoute(
                                    builder: (context) => const LoginPage(),
                                  ),
                                  (route) => false,
                                );
                              },
                              icon: const Icon(Icons.arrow_back),
                            ),

                            const SizedBox(width: 1),

                            const Image(
                              image: AssetImage('assets/images/mi.png'),
                              width: 50,
                              height: 50,
                              fit: BoxFit.contain,
                            ),
                          ],
                        ),
                      ),

                      const Divider(height: 1),

                      Expanded(
                        child: ListView(
                          padding: const EdgeInsets.only(top: 12),
                          children: menuItems.map((item) {
                            final isSelected = selectedPage == item;

                            return ListTile(
                              selected: isSelected,
                              selectedTileColor: Colors.blue.withValues(
                                alpha: 0.10,
                              ),
                              title: Text(
                                item,
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: isSelected
                                      ? Colors.blue
                                      : Colors.black87,
                                  fontWeight: isSelected
                                      ? FontWeight.bold
                                      : FontWeight.normal,
                                ),
                              ),
                              onTap: () {
                                setState(() {
                                  selectedPage = item;
                                });
                              },
                            );
                          }).toList(),
                        ),
                      ),
                    ],
                  ),
                ),

                _ResizableSidebarDivider(
                  isResizing: _isResizingSidebar,
                  onResizeStart: () {
                    setState(() {
                      _isResizingSidebar = true;
                    });
                  },
                  onResizeEnd: () {
                    setState(() {
                      _isResizingSidebar = false;
                    });
                  },
                  onResizeUpdate: (delta) {
                    setState(() {
                      _sidebarWidth = (_sidebarWidth + delta)
                          .clamp(_minSidebarWidth, availableMaxWidth)
                          .toDouble();
                    });
                  },
                  onReset: () {
                    setState(() {
                      _sidebarWidth = _defaultSidebarWidth;
                      _isResizingSidebar = false;
                    });
                  },
                ),

                // RIGHT CONTENT AREA
                Expanded(
                  child: Column(
                    children: [
                      SizedBox(
                        height: 60,
                        width: double.infinity,
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 20),
                          child: Align(
                            alignment: Alignment.centerLeft,
                            child: Text(
                              selectedPage == 'Dashboard'
                                  ? 'Welcome to Admin Dashboard'
                                  : selectedPage,
                              style: const TextStyle(fontSize: 20),
                            ),
                          ),
                        ),
                      ),

                      const Divider(height: 1),

                      // CONTENT CHANGES WITHOUT HIDING THE SIDEBAR
                      Expanded(child: _buildContent()),
                    ],
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }

  Widget _buildContent() {
    _visitedPages.add(selectedPage);

    for (final pageName in _visitedPages) {
      _pageCache.putIfAbsent(pageName, () => _createPage(pageName));
    }

    return Stack(
      fit: StackFit.expand,
      children: _visitedPages.map((pageName) {
        return Offstage(
          offstage: selectedPage != pageName,
          child: TickerMode(
            enabled: selectedPage == pageName,
            child: KeyedSubtree(
              key: ValueKey(pageName),
              child: _pageCache[pageName]!,
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _createPage(String pageName) {
    switch (pageName) {
      case 'Users':
        return const UserListPage(embedded: true);
      case 'Questions':
        return const QuestionListPage(embedded: true);
      case 'Topics':
        return const TopicPage(embedded: true);
      case 'Results':
        return const ExamResultPage();
      case 'Settings':
        return _buildPlaceholder('Settings');
      case 'Dashboard':
      default:
        return const DashboardPage();
    }
  }

  Widget _buildPlaceholder(String message) {
    return Center(
      child: Text(
        message,
        textAlign: TextAlign.center,
        style: const TextStyle(fontSize: 20, color: Colors.black87),
      ),
    );
  }
}

class _ResizableSidebarDivider extends StatefulWidget {
  final bool isResizing;
  final VoidCallback onResizeStart;
  final VoidCallback onResizeEnd;
  final ValueChanged<double> onResizeUpdate;
  final VoidCallback onReset;

  const _ResizableSidebarDivider({
    required this.isResizing,
    required this.onResizeStart,
    required this.onResizeEnd,
    required this.onResizeUpdate,
    required this.onReset,
  });

  @override
  State<_ResizableSidebarDivider> createState() =>
      _ResizableSidebarDividerState();
}

class _ResizableSidebarDividerState extends State<_ResizableSidebarDivider> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final highlight = _isHovered || widget.isResizing;

    return Tooltip(
      message: 'Drag to resize. Double-click to reset.',
      child: MouseRegion(
        cursor: SystemMouseCursors.resizeColumn,
        onEnter: (_) => setState(() => _isHovered = true),
        onExit: (_) => setState(() => _isHovered = false),
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onHorizontalDragStart: (_) => widget.onResizeStart(),
          onHorizontalDragUpdate: (details) =>
              widget.onResizeUpdate(details.delta.dx),
          onHorizontalDragEnd: (_) => widget.onResizeEnd(),
          onHorizontalDragCancel: widget.onResizeEnd,
          onDoubleTap: widget.onReset,
          child: SizedBox(
            width: 4,
            height: double.infinity,
            child: Center(
              child: Container(
                width: highlight ? 3 : 1,
                height: double.infinity,
                color: highlight ? Colors.blue : const Color(0xFFE0E0E0),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
