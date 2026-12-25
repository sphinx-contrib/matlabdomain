function form_feed_members()
%form_feed_members Print whose help a comment is when members share its line.
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
n = newline;
plain = {
    'help above, B; A', ['properties' n '% Above.' n 'B = 1; A = 1 % Own.' n]
    'keyword; A, own', ['properties; A = 1 % Own.' n 'B = 2' n]
    'keyword, A, own', ['properties, A = 1 % Own.' n 'B = 2' n]
    'A; B, comment inside B', ['properties' n 'A = 1; B = [1 % Inside.' n '2];' n]
    'B over two lines; A, own', ['properties' n 'B = [1' n '2]; A = 1 % Own.' n]
    'help inside B over two lines; A, own', ...
    ['properties' n 'B = [1 % Inside.' n '2]; A = 1 % Own.' n]
    };
disp('no such character')
for k = 1:size(plain, 1)
    name = sprintf('zqplain_%d', k);
    write(folder, name, ['classdef ' name n plain{k, 2} 'end' n 'end' n]);
    fprintf('  %s: A: %s; B: %s\n', plain{k, 1}, ...
        first_help([name '.A'], char(12)), first_help([name '.B'], char(12)));
end
for code = [11 12]
    c = char(code);
    fprintf('U+%04X\n', code);
    blocks = {
        'keyword, note, A, own', ['properties' c '% Note.' c 'A = 1 % Own.' n]
        'keyword, note, A', ['properties' c '% Note.' c 'A = 1' n]
        'keyword, A, own', ['properties' c 'A = 1 % Own.' n]
        'help above, keyword, note, A, own', ...
        ['% Above.' n 'properties' c '% Note.' c 'A = 1 % Own.' n]
        'note, A, own', ['properties' n '% Note.' c 'A = 1 % Own.' n]
        'note, A', ['properties' n '% Note.' c 'A = 1' n]
        'closer, A, own', ['properties' n '%{' n 'Text.' n '%}' c 'A = 1 % Own.' n]
        'help above, note, A, own', ...
        ['properties' n '% Above.' n '% Note.' c 'A = 1 % Own.' n]
        'B, note, A, own', ['properties' n 'B = 1 % Note.' c 'A = 1 % Own.' n]
        'B, note, A', ['properties' n 'B = 1 % Note.' c 'A = 1' n]
        'B, A, own', ['properties' n 'B = 1' c 'A = 1 % Own.' n]
        'help above, B, note, A, own', ...
        ['properties' n '% Above.' n 'B = 1 % Note.' c 'A = 1 % Own.' n]
        'A, comment inside, own', ['properties' n 'A = [1 % Inside.' c '2]; % Own.' n]
        'A, comment inside', ['properties' n 'A = [1 % Inside.' c '2];' n]
        'A, two comments inside, own', ...
        ['properties' n 'A = [1 % Inside.' c '2 % Two.' c '3]; % Own.' n]
        'A inside, B, own', ...
        ['properties' n 'A = [1 % Inside.' c '2]; B = 2 % Own.' n]
        'A, own, B on the next line of code, own', ...
        ['properties' n 'A = 1' c '% Own.' c 'B = 2 % Two.' n]
        };
    for k = 1:size(blocks, 1)
        name = sprintf('zqmember_%d_%d', code, k);
        write(folder, name, ['classdef ' name n blocks{k, 2} 'end' n 'end' n]);
        line = sprintf('  %s: A: %s', blocks{k, 1}, first_help([name '.A'], c));
        if contains(blocks{k, 2}, 'B = ')
            line = [line '; B: ' first_help([name '.B'], c)]; %#ok<AGROW>
        end
        disp(line)
    end
    others = {
        'enumeration, keyword, note, A, own', ...
        ['enumeration' c '% Note.' c 'A % Own.' n]
        'enumeration, B, note, A, own', ['enumeration' n 'B % Note.' c 'A % Own.' n]
        'abstract method, keyword, note, A, own', ...
        ['methods (Abstract)' c '% Note.' c 'A(x) % Own.' n]
        'abstract method, B, note, A, own', ...
        ['methods (Abstract)' n 'B(x) % Note.' c 'A(x) % Own.' n]
        };
    for k = 1:size(others, 1)
        name = sprintf('zqother_%d_%d', code, k);
        write(folder, name, ['classdef ' name n others{k, 2} 'end' n 'end' n]);
        line = sprintf('  %s: A: %s', others{k, 1}, first_help([name '.A'], c));
        if contains(others{k, 1}, ', B,')
            line = [line '; B: ' first_help([name '.B'], c)]; %#ok<AGROW>
        end
        disp(line)
    end
end
end

function text = first_help(name, c)
% The help text, without the lines that help adds itself.
text = regexprep(help(name), '\n\s*Documentation for .*$', '');
if contains(text, ' is a')
    text = 'none';
end
text = strrep(strrep(strtrim(text), c, '<c>'), newline, '<LF>');
end

function write(folder, name, text)
file = fopen(fullfile(folder, [name '.m']), 'w');
fwrite(file, unicode2native(text, 'UTF-8'));
fclose(file);
rehash
end

function remove(folder)
rmpath(folder);
rmdir(folder, 's');
end
