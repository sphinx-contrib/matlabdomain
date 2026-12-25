function block_comment_blanks()
%block_comment_blanks Print which characters may stand beside %{ and %}.
codes = [0:9 11 12 14:25 27:32 127 133 160 5760 6158 8192:8207 8232 8233 ...
    8239 8287 8288 12288 65279];
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
n = newline;
places = ["before %{", "after %{", "before %}", "after %}", ...
    "after an inline %{", "ends a line"];
found = false(numel(codes), numel(places));
for i = 1:numel(codes)
    c = char(codes(i));
    texts = {
        ['x = 1;' n c '%{' n ')' n '%}' n 'x = 2;' n]
        ['x = 1;' n '%{' c n ')' n '%}' n 'x = 2;' n]
        ['x = 1;' n '%{' n ')' n c '%}' n 'x = 2;' n]
        ['x = 1;' n '%{' n ')' n '%}' c n 'x = 2;' n]
        ['x = 1; %{' c n 'x = 2;' n]
        ['x = 1; % ' c ' x = 2;' n]
        };
    for k = 1:numel(texts)
        name = sprintf('zqblank_%d_%d', codes(i), k);
        file = fopen(fullfile(folder, [name '.m']), 'w');
        fwrite(file, unicode2native(texts{k}, 'UTF-8'));
        fclose(file);
        rehash
        found(i, k) = isequal(run_one(name), 2);
    end
end
for k = 1:numel(places)
    if all(found(:, k))
        list = "all";
    else
        list = join(compose("U+%04X", codes(found(:, k))'), ", ");
    end
    fprintf('%s: %s\n', places(k), list);
end
end

function x = run_one(name)
x = [];
try
    evalc(name);
catch
    x = [];
end
end

function remove(folder)
rmpath(folder);
rmdir(folder, 's');
end
