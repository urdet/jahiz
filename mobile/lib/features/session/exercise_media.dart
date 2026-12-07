import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import 'session_data.dart';

Uri? exerciseMediaUri(String origin, dynamic value) {
  if (value is! String ||
      value.isEmpty ||
      value.trim() != value ||
      RegExp(r'[\x00-\x20\\]').hasMatch(value))
    return null;
  if (value.startsWith('/') && !value.startsWith('//')) {
    final base = Uri.tryParse(origin);
    return base?.hasAuthority == true ? base!.resolve(value) : null;
  }
  final uri = Uri.tryParse(value);
  if (uri == null ||
      uri.scheme != 'https' ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty)
    return null;
  if (uri.host == 'youtu.be' ||
      uri.host.endsWith('.youtube.com') ||
      uri.host == 'youtube.com' ||
      uri.host == 'youtube-nocookie.com' ||
      uri.host.endsWith('.youtube-nocookie.com')) {
    final parts = uri.pathSegments;
    final id = uri.host == 'youtu.be' && parts.length == 1
        ? parts.first
        : parts.length == 1 && parts.first == 'watch'
        ? uri.queryParameters['v']
        : parts.length == 2 && {'embed', 'shorts', 'live'}.contains(parts.first)
        ? parts.last
        : null;
    if (!RegExp(r'^[A-Za-z0-9_-]{11}$').hasMatch(id ?? '')) return null;
  }
  return uri;
}

class ExerciseMedia extends StatefulWidget {
  const ExerciseMedia({
    super.key,
    required this.item,
    required this.origin,
    required this.beforeExternal,
  });
  final Json item;
  final String origin;
  final Future<void> Function() beforeExternal;
  @override
  State<ExerciseMedia> createState() => _ExerciseMediaState();
}

class _ExerciseMediaState extends State<ExerciseMedia> {
  int slide = 0;
  bool play = false, failed = false;
  @override
  Widget build(BuildContext context) {
    final type = widget.item['type'];
    final urls = type == 'slides'
        ? widget.item['urls'] as List? ?? []
        : [widget.item['url']];
    final caption = widget.item['caption']?.toString() ?? '';
    final uri = slide < urls.length
        ? exerciseMediaUri(widget.origin, urls[slide])
        : null;
    final isVideo = type == 'video';
    final open = isVideo || type == 'gif' && !play;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (uri == null || failed)
          const Text('تعذّر عرض الوسائط. تعليمات التمرين متاحة في هذه الصفحة.')
        else if (open)
          OutlinedButton.icon(
            icon: const Icon(Icons.play_arrow),
            label: Text(
              isVideo
                  ? 'فتح الفيديو في المشغّل الخارجي'
                  : 'تشغيل الصورة المتحرّكة',
            ),
            onPressed: () async {
              if (!isVideo) {
                setState(() => play = true);
                return;
              }
              try {
                await widget.beforeExternal();
                if (!await launchUrl(
                      uri,
                      mode: LaunchMode.externalApplication,
                    ) &&
                    mounted) {
                  setState(() => failed = true);
                }
              } catch (_) {
                if (mounted) setState(() => failed = true);
              }
            },
          )
        else
          Image.network(
            uri.toString(),
            fit: BoxFit.contain,
            height: 210,
            semanticLabel: caption.isEmpty ? 'صورة التمرين' : caption,
            errorBuilder: (_, e, s) =>
                const Text('تعذّر تحميل الصورة. يمكنك قراءة التعليمات.'),
          ),
        if (caption.isNotEmpty) Text(caption),
        if (type == 'gif' && play)
          TextButton(
            onPressed: () => setState(() => play = false),
            child: const Text('إيقاف الصورة'),
          ),
        if (type == 'slides' && urls.length > 1)
          Wrap(
            spacing: 8,
            children: [
              TextButton(
                onPressed: slide > 0
                    ? () => setState(() {
                        slide--;
                        failed = false;
                      })
                    : null,
                child: const Text('الصورة السابقة'),
              ),
              Text([slide + 1, urls.length].join(' / ')),
              TextButton(
                onPressed: slide + 1 < urls.length
                    ? () => setState(() {
                        slide++;
                        failed = false;
                      })
                    : null,
                child: const Text('الصورة التالية'),
              ),
            ],
          ),
      ],
    );
  }
}
