function priv_below_sub(R)
% Private folders below subfolders of a class folder: function, script, class.
if ~isfolder(R), mkdir(R); end
fprintf('version %s\n', version('-release'));
spill(R,'p/@ZqC/ZqC.m','classdef ZqC\nend\n');
% public file of the same name as a private one, first on the path
spill(R,'lib/zqpriv.m','function r = zqpriv()\nr = ''PUBLIC in lib'';\nend\n');
subs = {'p/@ZqC/sub','p/@ZqC/sub/deeper','p/@ZqC/private/sub','p/@ZqC/+q/x','p/+n/@ZqD/sub','p/plain'};
spill(R,'p/+n/@ZqD/ZqD.m','classdef ZqD\nend\n');
for k = 1:numel(subs)
    s = subs{k};
    spill(R,[s '/zqcallf.m'],'function r = zqcallf()\nr = zqpriv();\nend\n');
    spill(R,[s '/zqcalls.m'],'function r = zqcalls()\nzqprivs\nr = x;\nend\n');
    spill(R,[s '/zqcallc.m'],'function r = zqcallc()\nr = class(ZqPrivC());\nend\n');
    spill(R,[s '/private/zqpriv.m'],'function r = zqpriv()\nr = ''private function'';\nend\n');
    spill(R,[s '/private/zqprivs.m'],'x = ''private script'';\n');
    spill(R,[s '/private/ZqPrivC.m'],'classdef ZqPrivC\nend\n');
end
old = path; c = onCleanup(@() path(old));
for k = 1:numel(subs)
    s = subs{k};
    path(old); addpath(fullfile(R,'lib'), fullfile(R,'p'), fullfile(R,s)); rehash
    fprintf('--- %s\n', s);
    for f = {'zqcallf','zqcalls','zqcallc'}
        clear functions %#ok<CLFUNC>
        try, r = feval(f{1}); catch e, r = [e.identifier ' | ' strtok(e.message,newline)]; end
        fprintf('  %-8s %s\n', f{1}, r);
    end
end
end
function spill(R,f,t)
f = fullfile(R,f); if ~isfolder(fileparts(f)), mkdir(fileparts(f)); end
h = fopen(f,'w'); fprintf(h,t); fclose(h);
end
