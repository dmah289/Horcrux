using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Horcrux.Editor.Utilities
{
    /// <summary>
    /// Sửa, đọc scene asset bằng code (eval, tool) mà không đổi bộ scene developer đang mở: scene chưa mở thì mở additive rồi
    /// đóng lại; scene đang mở thì làm tại chỗ.
    /// </summary>
    public static class SceneEdit
    {
        /// <summary>
        /// Gọi edit rồi lưu. Scene đang mở mà có thay đổi chưa lưu thì ném trước khi sửa, vì lưu sẽ ghi luôn phần của developer.
        /// Edit ném thì không lưu: scene mở ở đây đóng bỏ thay đổi, scene đang mở sẵn giữ phần dở trong bộ nhớ. Trả đường dẫn.
        /// </summary>
        public static string Edit(string scenePath, Action<Scene> edit)
        {
            var open = SceneManager.GetSceneByPath(scenePath);
            if (open.isLoaded && open.isDirty)
                throw new InvalidOperationException(scenePath + " đang mở và có thay đổi chưa lưu: lưu hay bỏ trước");
            return With(scenePath, scene =>
            {
                edit(scene);
                // Undo.RecordObject chỉ được ghi ở cuối khung: để sau lúc lưu thì scene lại bị đánh dấu chưa lưu.
                Undo.FlushUndoRecordObjects();
                if (!EditorSceneManager.SaveScene(scene))
                    throw new InvalidOperationException("không lưu được " + scenePath);
                return scenePath;
            });
        }

        /// <summary>Đọc mà không lưu. Scene chưa mở thì đọc bản trên đĩa — dùng để soát thứ <see cref="Edit"/> vừa lưu.</summary>
        public static T Read<T>(string scenePath, Func<Scene, T> read) => With(scenePath, read);

        /// <summary>
        /// Object theo đường dẫn từ root, đoạn đầu là tên root (như <c>prefab_yaml.py path</c> in), kể cả object tắt.
        /// Không có thì ném, kèm tên các root.
        /// </summary>
        public static Transform Find(Scene scene, string path)
        {
            var slash = path.IndexOf('/');
            var rootName = slash < 0 ? path : path.Substring(0, slash);
            var roots = "";
            foreach (var root in scene.GetRootGameObjects())
            {
                roots += (roots.Length == 0 ? "" : ", ") + root.name;
                if (root.name != rootName)
                    continue;
                var found = slash < 0 ? root.transform : root.transform.Find(path.Substring(slash + 1));
                if (found != null)
                    return found;
            }
            throw new ArgumentException("không có " + path + " trong " + scene.path + "; root: " + roots);
        }

        private static T With<T>(string scenePath, Func<Scene, T> work)
        {
            var scene = SceneManager.GetSceneByPath(scenePath);
            var openedHere = !scene.isLoaded;
            if (openedHere)
                scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Additive);
            try
            {
                return work(scene);
            }
            finally
            {
                if (openedHere)
                    EditorSceneManager.CloseScene(scene, true);
            }
        }
    }
}
