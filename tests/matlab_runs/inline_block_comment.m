function inline_block_comment()
%inline_block_comment Print how MATLAB reads a %{ that is not on a line by itself.
cases = {
    'after_semicolon', ["x = 1; %{", "x = 2;"]
    'after_value', ["x = 1 %{", "x = 2;"]
    'blanks_after', ["x = 1; %{  ", "x = 2;"]
    'closed_later', ["x = 1; %{", "x = 2;", "%}"]
    'in_a_matrix', ["x = [1 %{", "2];"]
    'after_keyword', ["if true %{", "x = 2;", "end"]
    'after_dots', ["x = [1 ... %{", "2];"]
    'then_a_block', ["x = 1; %{", "x = 2;", "%{", "x = 3;", "%}"]
    'inside_a_block', ["x = 1;", "%{", "text %{", "%}", "x = 2;"]
    'after_percent', ["x = 1;", "% %{", "x = 2;"]
    'own_line', ["x = 1;", "%{", "x = 2;"]
    };
folder = tempname;
mkdir(folder);
addpath(folder);
cleaner = onCleanup(@() remove(folder));
disp(version)
for k = 1:size(cases, 1)
    name = cases{k, 1};
    writelines(cases{k, 2}, fullfile(folder, name + ".m"));
    rehash
    try
        fprintf('%s: x = %s\n', name, mat2str(run_one(name)));
    catch err
        fprintf('%s: %s\n', name, err.identifier);
    end
end
writelines(["classdef ZqInline", "properties", "A = 1; %{", "B % Own.", "end", "end"], ...
    fullfile(folder, "ZqInline.m"));
rehash
fprintf('ZqInline: %s\n', strjoin({meta.class.fromName('ZqInline').PropertyList.Name}, ', '));
fprintf('help ZqInline.A: %s\n', strtrim(help('ZqInline.A')));
end

function x = run_one(name)
x = [];
evalc(name);
end

function remove(folder)
rmpath(folder);
rmdir(folder, 's');
end
